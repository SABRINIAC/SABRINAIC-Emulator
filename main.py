import time
import registers as registersLib
import bus as busLib
import alu as aluLib
import sam as samLib
import microcode as microcodeLib

registers = registersLib.RegistersHandler()
dataBus = busLib.EightBitDataBus()
alu = aluLib.ALUManager(registers.A, registersLib.BusRegisterWrapper(dataBus), registers.FLAGS )
sam = samLib.MemorySAM(addressBits=8) # We really have 16 bits for address width but we want to simulate it quickly at a low clock rate so I'm going to use 8 bits as a placeholder

registers.MEMORY = registersLib.SAMSourcedRegister(sam) # link the register to the SAM
registers.ALU_OUT = registersLib.ALUSourcedRegister(alu)

# the example program forced into the memory
sam.data[0] = 0x06
sam.data[1] = 0x02
sam.data[2] = 0x80
sam.data[3] = 0x57
sam.data[4] = 0xC3
sam.data[5] = 0x02
sam.data[6] = 0x00

CPU_State = 0 # 0 = fetch, 1 = execute
opcodeExecuting = 0x00
microcodeIndex = 0
holdClockStatus = 0

def executeMicrocode(microinstruction: int=0):
    global holdClockStatus

    baseRegsOut = (microinstruction >> 21) & 0b1111
    pcspRegsOut = (microinstruction >> 16) & 0b111
    mthModuleSel = (microinstruction >> 13) & 0b111
    
    baseRegsWrite = (microinstruction >> 7) & 0b1111
    pcspRegsWrite = (microinstruction >> 2) & 0b111
    
    
    registers.W_TEMP.setBusState(dataBus, ((microinstruction >> 26) & 1)==1)
    registers.Z_TEMP.setBusState(dataBus, ((microinstruction >> 25) & 1)==1)

    registers.B.setBusState(dataBus, (baseRegsOut == 0b0001))
    registers.C.setBusState(dataBus, (baseRegsOut == 0b0011))
    registers.D.setBusState(dataBus, (baseRegsOut == 0b0101))
    registers.E.setBusState(dataBus, (baseRegsOut == 0b0111))
    registers.H.setBusState(dataBus, (baseRegsOut == 0b1001))
    registers.L.setBusState(dataBus, (baseRegsOut == 0b1011))
    registers.MEMORY.setBusState(dataBus, (baseRegsOut == 0b1101))
    registers.A.setBusState(dataBus, (baseRegsOut == 0b1111))

    registers.ALU_OUT.setBusState(dataBus, ((microinstruction >> 20) & 1)==1)
    registers.FLAGS.setBusState(dataBus, ((microinstruction >> 19) & 1)==1)

    registers.SP_1.setBusState(dataBus, pcspRegsOut == 0b001)
    registers.SP_2.setBusState(dataBus, pcspRegsOut == 0b011)
    registers.PC_1.setBusState(dataBus, pcspRegsOut == 0b101)
    registers.PC_2.setBusState(dataBus, pcspRegsOut == 0b111)
    
    alu.adder.setBusState(alu.aluBus, (mthModuleSel == 0b000))
    alu.subtractor.setBusState(alu.aluBus, (mthModuleSel == 0b001))
    alu.ANDer.setBusState(alu.aluBus, (mthModuleSel == 0b010))
    alu.XORer.setBusState(alu.aluBus, (mthModuleSel == 0b011))
    alu.ORer.setBusState(alu.aluBus, (mthModuleSel == 0b100))
    alu.NOTer.setBusState(alu.aluBus, (mthModuleSel == 0b101))
    alu.rotateLeft.setBusState(alu.aluBus, (mthModuleSel == 0b110))
    alu.rotateRight.setBusState(alu.aluBus, (mthModuleSel == 0b111))
    
    # writes
    if (microinstruction >> 12) & 1: registers.W_TEMP.write(dataBus.getBusValue())
    if (microinstruction >> 11) & 1: registers.Z_TEMP.write(dataBus.getBusValue())

    if baseRegsWrite == 0b0001: registers.B.write(dataBus.getBusValue())
    if baseRegsWrite == 0b0011: registers.C.write(dataBus.getBusValue())
    if baseRegsWrite == 0b0101: registers.D.write(dataBus.getBusValue())
    if baseRegsWrite == 0b0111: registers.E.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1001: registers.H.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1011: registers.L.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1101: registers.MEMORY.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1111: registers.A.write(dataBus.getBusValue())

    if (microinstruction >> 6) & 1: registers.ALU_OUT.write(None)
    if (microinstruction >> 5) & 1: registers.FLAGS.write(dataBus.getBusValue()) # warning: we might not want to write directly into flags here.
    
    if pcspRegsWrite == 0b001: registers.SP_1.write(dataBus.getBusValue())
    if pcspRegsWrite == 0b011: registers.SP_2.write(dataBus.getBusValue())
    if pcspRegsWrite == 0b101: registers.PC_1.write(dataBus.getBusValue())
    if pcspRegsWrite == 0b111: registers.PC_2.write(dataBus.getBusValue())

    if (microinstruction >> 1) & 1: holdClockStatus = 1
    if (microinstruction >> 0) & 1: registers.write16Bits(registers.PC_1, registers.PC_2, (registers.read16Bits(registers.PC_1, registers.PC_2)+1) ) # Increment PC


while True:
    time.sleep(1 / 500) # 500 Hz
    
    sam.clockTick()
    isSamAddrEq = sam.isAddressEq( registers.read16Bits(registers.PC_1, registers.PC_2) )
    
    if CPU_State == 0:
        # fetch
        if isSamAddrEq == False:
            continue # SAM address & PC address are not equal. Skip until they are
        opcodeExecuting = sam.read()
        CPU_State = 1
    elif CPU_State == 1:
        # execute
        if isSamAddrEq == False and holdClockStatus==1: continue
        holdClockStatus = 0
        
        microcode = microcodeLib.getMicrocodeFromOpcode(opcodeExecuting)[microcodeIndex]
        microcodeIndex += 1
        executeMicrocode(microcode)
        print(microcode, bin(microcode).split("b")[1].zfill(27))
        
        if microcode == 0b001: # all 0s followed by a single 1
            CPU_State = 0
            microcodeIndex = 0

    print(f"""Registers:
W Z : {registers.W_TEMP.getValue()} {registers.Z_TEMP.getValue()} \t {bin(registers.W_TEMP.getValue()).split("b")[1].zfill(8)} {bin(registers.Z_TEMP.getValue()).split("b")[1].zfill(8)}
B C : {registers.B.getValue()} {registers.C.getValue()} \t {bin(registers.B.getValue()).split("b")[1].zfill(8)} {bin(registers.C.getValue()).split("b")[1].zfill(8)}
D E : {registers.D.getValue()} {registers.E.getValue()} \t {bin(registers.D.getValue()).split("b")[1].zfill(8)} {bin(registers.E.getValue()).split("b")[1].zfill(8)}
H L : {registers.H.getValue()} {registers.L.getValue()} \t {bin(registers.H.getValue()).split("b")[1].zfill(8)} {bin(registers.L.getValue()).split("b")[1].zfill(8)}
S P : {registers.read16Bits(registers.SP_1, registers.SP_2)} \t {bin(registers.read16Bits(registers.SP_1, registers.SP_2)).split("b")[1].zfill(16)}
P C : {registers.read16Bits(registers.PC_1, registers.PC_2)} \t {bin(registers.read16Bits(registers.PC_1, registers.PC_2)).split("b")[1].zfill(16)}
A F : {registers.A.getValue()} {registers.FLAGS.getValue()} \t {bin(registers.A.getValue()).split("b")[1].zfill(8)} {bin(registers.FLAGS.getValue()).split("b")[1].zfill(8)}
{holdClockStatus=}
Opcode={hex(opcodeExecuting)}
""")
    

