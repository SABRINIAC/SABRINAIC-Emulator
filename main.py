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

def executeMicrocode(microcode: int=0):
    global holdClockStatus
    
    registers.W_TEMP.setBusState(dataBus, ((microcode >> 41) & 1)==1)
    registers.Z_TEMP.setBusState(dataBus, ((microcode >> 40) & 1)==1)
    
    registers.B.setBusState(dataBus, ((microcode >> 39) & 1)==1)
    registers.C.setBusState(dataBus, ((microcode >> 38) & 1)==1)
    registers.D.setBusState(dataBus, ((microcode >> 37) & 1)==1)
    registers.E.setBusState(dataBus, ((microcode >> 36) & 1)==1)
    registers.H.setBusState(dataBus, ((microcode >> 35) & 1)==1)
    registers.L.setBusState(dataBus, ((microcode >> 34) & 1)==1)
    registers.A.setBusState(dataBus, ((microcode >> 33) & 1)==1)
    registers.MEMORY.setBusState(dataBus, ((microcode >> 32) & 1)==1)
    registers.ALU_OUT.setBusState(dataBus, ((microcode >> 31) & 1)==1)
    registers.FLAGS.setBusState(dataBus, ((microcode >> 30) & 1)==1)

    registers.SP_1.setBusState(dataBus, ((microcode >> 29) & 1)==1)
    registers.SP_2.setBusState(dataBus, ((microcode >> 28) & 1)==1)
    registers.PC_1.setBusState(dataBus, ((microcode >> 27) & 1)==1)
    registers.PC_2.setBusState(dataBus, ((microcode >> 26) & 1)==1)
    alu.adder.setBusState(alu.aluBus, ((microcode >> 25) & 1)==1)
    alu.subtractor.setBusState(alu.aluBus, ((microcode >> 24) & 1)==1)
    alu.ANDer.setBusState(alu.aluBus, ((microcode >> 23) & 1)==1)
    alu.XORer.setBusState(alu.aluBus, ((microcode >> 22) & 1)==1)
    alu.ORer.setBusState(alu.aluBus, ((microcode >> 21) & 1)==1)
    alu.NOTer.setBusState(alu.aluBus, ((microcode >> 20) & 1)==1)
    
    alu.rotateLeft.setBusState(alu.aluBus, ((microcode >> 19) & 1)==1)
    alu.rotateRight.setBusState(alu.aluBus, ((microcode >> 18) & 1)==1)
    if (microcode >> 17) & 1: registers.W_TEMP.write(dataBus.getBusValue())
    if (microcode >> 16) & 1: registers.Z_TEMP.write(dataBus.getBusValue())
    if (microcode >> 15) & 1: registers.B.write(dataBus.getBusValue())
    if (microcode >> 14) & 1: registers.C.write(dataBus.getBusValue())
    if (microcode >> 13) & 1: registers.D.write(dataBus.getBusValue())
    if (microcode >> 12) & 1: registers.E.write(dataBus.getBusValue())
    if (microcode >> 11) & 1: registers.H.write(dataBus.getBusValue())
    if (microcode >> 10) & 1: registers.L.write(dataBus.getBusValue())
    
    if (microcode >> 9) & 1: registers.A.write(dataBus.getBusValue())
    if (microcode >> 8) & 1: registers.MEMORY.write(dataBus.getBusValue()) # you probably want to hold the clock before writing when programming the microcode
    if (microcode >> 7) & 1: registers.ALU_OUT.write(None)
    if (microcode >> 6) & 1: registers.FLAGS.write(dataBus.getBusValue()) # warning: we might not want to write directly into flags here.
    if (microcode >> 5) & 1: registers.SP_1.write(dataBus.getBusValue())
    if (microcode >> 4) & 1: registers.SP_2.write(dataBus.getBusValue())
    if (microcode >> 3) & 1: registers.PC_1.write(dataBus.getBusValue())
    if (microcode >> 2) & 1: registers.PC_2.write(dataBus.getBusValue())
    if (microcode >> 1) & 1: holdClockStatus = 1
    if (microcode >> 0) & 1: registers.write16Bits(registers.PC_1, registers.PC_2, (registers.read16Bits(registers.PC_1, registers.PC_2)+1) ) # Increment PC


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
        print(microcode, bin(microcode).split("b")[1].zfill(42))
        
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
    

