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
    
    # For the purpose of our emulator we we clear all the bus states before re-adding the ones we want. This is a byproduct of using indexed registers instead of 1 bit per register
    registers.B.setBusState(dataBus, False)
    registers.C.setBusState(dataBus, False)
    registers.D.setBusState(dataBus, False)
    registers.E.setBusState(dataBus, False)
    registers.H.setBusState(dataBus, False)
    registers.L.setBusState(dataBus, False)
    registers.A.setBusState(dataBus, False)
    registers.MEMORY.setBusState(dataBus, False)
    registers.SP_1.setBusState(dataBus, False)
    registers.SP_2.setBusState(dataBus, False)
    registers.PC_1.setBusState(dataBus, False)
    registers.PC_2.setBusState(dataBus, False)
    alu.adder.setBusState(alu.aluBus, False)
    alu.subtractor.setBusState(alu.aluBus, False)
    alu.ANDer.setBusState(alu.aluBus, False)
    alu.XORer.setBusState(alu.aluBus, False)
    alu.ORer.setBusState(alu.aluBus, False)
    alu.NOTer.setBusState(alu.aluBus, False)
    alu.rotateLeft.setBusState(alu.aluBus, False)
    alu.rotateRight.setBusState(alu.aluBus, False)
    
    
    baseRegsOut = (microinstruction >> 21) & 0b1111
    pcspRegsOut = (microinstruction >> 16) & 0b111
    mthModuleSel = (microinstruction >> 13) & 0b111
    
    baseRegsWrite = (microinstruction >> 7) & 0b1111
    pcspRegsWrite = (microinstruction >> 2) & 0b111
    
    
    registers.W_TEMP.setBusState(dataBus, ((microinstruction >> 26) & 1)==1)
    registers.Z_TEMP.setBusState(dataBus, ((microinstruction >> 25) & 1)==1)
    # if we are showing a register then we put it on the bus
    if baseRegsOut & 1 == 1:
        brOut = None
        if baseRegsOut == 0b0001: brOut = registers.B
        if baseRegsOut == 0b0011: brOut = registers.C
        if baseRegsOut == 0b0101: brOut = registers.D
        if baseRegsOut == 0b0111: brOut = registers.E
        if baseRegsOut == 0b1001: brOut = registers.H
        if baseRegsOut == 0b1011: brOut = registers.L
        if baseRegsOut == 0b1101: brOut = registers.MEMORY
        if baseRegsOut == 0b1111: brOut = registers.A
        brOut.setBusState(dataBus, True)
    registers.ALU_OUT.setBusState(dataBus, ((microinstruction >> 20) & 1)==1)
    registers.FLAGS.setBusState(dataBus, ((microinstruction >> 19) & 1)==1)
    if pcspRegsOut & 1 == 1:
        pcspOut = None
        if pcspRegsOut == 0b001: pcspOut = registers.SP_1
        if pcspRegsOut == 0b011: pcspOut = registers.SP_2
        if pcspRegsOut == 0b101: pcspOut = registers.PC_1
        if pcspRegsOut == 0b111: pcspOut = registers.PC_2
        pcspOut.setBusState(dataBus, True)
    
    if mthModuleSel == 0b000: alu.adder.setBusState(alu.aluBus, True)
    if mthModuleSel == 0b001: alu.subtractor.setBusState(alu.aluBus, True)
    if mthModuleSel == 0b010: alu.ANDer.setBusState(alu.aluBus, True)
    if mthModuleSel == 0b011: alu.XORer.setBusState(alu.aluBus, True)
    if mthModuleSel == 0b100: alu.ORer.setBusState(alu.aluBus, True)
    if mthModuleSel == 0b101: alu.NOTer.setBusState(alu.aluBus, True)
    if mthModuleSel == 0b110: alu.rotateLeft.setBusState(alu.aluBus, True)
    if mthModuleSel == 0b111: alu.rotateRight.setBusState(alu.aluBus, True)
    
    # writes
    if (microinstruction >> 12) & 1: registers.W_TEMP.write(dataBus.getBusValue())
    if (microinstruction >> 11) & 1: registers.Z_TEMP.write(dataBus.getBusValue())
    if baseRegsWrite & 1 == 1:
        brWrite = None
        if baseRegsWrite == 0b0001: brWrite = registers.B
        if baseRegsWrite == 0b0011: brWrite = registers.C
        if baseRegsWrite == 0b0101: brWrite = registers.D
        if baseRegsWrite == 0b0111: brWrite = registers.E
        if baseRegsWrite == 0b1001: brWrite = registers.H
        if baseRegsWrite == 0b1011: brWrite = registers.L
        if baseRegsWrite == 0b1101: brWrite = registers.MEMORY
        if baseRegsWrite == 0b1111: brWrite = registers.A
        brWrite.write(dataBus.getBusValue())
    if (microinstruction >> 6) & 1: registers.ALU_OUT.write(None)
    if (microinstruction >> 5) & 1: registers.FLAGS.write(dataBus.getBusValue()) # warning: we might not want to write directly into flags here.
    if pcspRegsWrite & 1 == 1:
        pcspWrite = None
        if pcspRegsWrite == 0b001: pcspWrite = registers.SP_1
        if pcspRegsWrite == 0b011: pcspWrite = registers.SP_2
        if pcspRegsWrite == 0b101: pcspWrite = registers.PC_1
        if pcspRegsWrite == 0b111: pcspWrite = registers.PC_2
        print(pcspRegsWrite >> 1, pcspWrite)
        pcspWrite.write(dataBus.getBusValue())
    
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
    

