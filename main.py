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

registers.M = registersLib.SAMPointerRegister(sam, registers.SAM_ADDR_1, registers.SAM_ADDR_2) # link the register to the SAM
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
microcodeIndex = 0
holdClockStatus = 0

def executeMicrocode(microinstruction: int=0):
    global holdClockStatus

    # WZabcdUFSPCMTHWZabcdUFSPACki
    baseRegsOut = (microinstruction >> 22) & 0b1111
    pcspRegsOut = (microinstruction >> 17) & 0b111
    mthModuleSel = (microinstruction >> 14) & 0b111
    
    baseRegsWrite = (microinstruction >> 8) & 0b1111
    pcspaRegsWrite = (microinstruction >> 2) & 0b1111 # 1 extra bit since we need "A" for the sam address registers
    
    
    registers.W_TEMP.setBusState(dataBus, ((microinstruction >> 27) & 1)==1)
    registers.Z_TEMP.setBusState(dataBus, ((microinstruction >> 26) & 1)==1)

    registers.B.setBusState(dataBus, (baseRegsOut == 0b0001))
    registers.C.setBusState(dataBus, (baseRegsOut == 0b0011))
    registers.D.setBusState(dataBus, (baseRegsOut == 0b0101))
    registers.E.setBusState(dataBus, (baseRegsOut == 0b0111))
    registers.H.setBusState(dataBus, (baseRegsOut == 0b1001))
    registers.L.setBusState(dataBus, (baseRegsOut == 0b1011))
    registers.M.setBusState(dataBus, (baseRegsOut == 0b1101))
    registers.A.setBusState(dataBus, (baseRegsOut == 0b1111))

    registers.ALU_OUT.setBusState(dataBus, ((microinstruction >> 21) & 1)==1)
    registers.FLAGS.setBusState(dataBus, ((microinstruction >> 20) & 1)==1)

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
    if (microinstruction >> 13) & 1: registers.W_TEMP.write(dataBus.getBusValue())
    if (microinstruction >> 12) & 1: registers.Z_TEMP.write(dataBus.getBusValue())

    if baseRegsWrite == 0b0001: registers.B.write(dataBus.getBusValue())
    if baseRegsWrite == 0b0011: registers.C.write(dataBus.getBusValue())
    if baseRegsWrite == 0b0101: registers.D.write(dataBus.getBusValue())
    if baseRegsWrite == 0b0111: registers.E.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1001: registers.H.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1011: registers.L.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1101: registers.M.write(dataBus.getBusValue())
    if baseRegsWrite == 0b1111: registers.A.write(dataBus.getBusValue())

    if (microinstruction >> 7) & 1: registers.ALU_OUT.write(None)
    if (microinstruction >> 6) & 1: registers.FLAGS.write(dataBus.getBusValue()) # warning: we might not want to write directly into flags here.
    
    if pcspaRegsWrite == 0b0001: registers.SP_1.write(dataBus.getBusValue())
    if pcspaRegsWrite == 0b0011: registers.SP_2.write(dataBus.getBusValue())
    if pcspaRegsWrite == 0b0101: registers.PC_1.write(dataBus.getBusValue())
    if pcspaRegsWrite == 0b0111: registers.PC_2.write(dataBus.getBusValue())
    if pcspaRegsWrite == 0b1001: registers.SAM_ADDR_1.write(dataBus.getBusValue())
    if pcspaRegsWrite == 0b1011: registers.SAM_ADDR_2.write(dataBus.getBusValue())
    if pcspaRegsWrite == 0b1101: registers.INSTRUCTION.write(dataBus.getBusValue())

    if (microinstruction >> 1) & 1: holdClockStatus = 1
    if (microinstruction >> 0) & 1: registers.write16Bits(registers.PC_1, registers.PC_2, (registers.read16Bits(registers.PC_1, registers.PC_2)+1) ) # Increment PC


while True:
    time.sleep(1 / 500) # 500 Hz
    
    sam.clockTick()
    isSamAddrEq = sam.isAddressEq( registers.read16Bits(registers.SAM_ADDR_1, registers.SAM_ADDR_2) )
    if isSamAddrEq == False and holdClockStatus==1: continue
    
    opcodeExecuting = registers.INSTRUCTION.getValue()
    
    if CPU_State == 0:
        # fetch
        microcode = microcodeLib.getMicrocodeFromOpcode("FETCH")[microcodeIndex]
        microcodeIndex += 1
        
        print(f"FETCH {microcodeIndex}/7", microcode, bin(microcode).split("b")[1].zfill(28))
        executeMicrocode(microcode)
        
        if microcode == 0:
            microcodeIndex = 0
            CPU_State = 1
    elif CPU_State == 1:
        # execute
        holdClockStatus = 0
        sourceBits = (opcodeExecuting >> 0) & 0b111 # bits 0 - 2
        destBits = (opcodeExecuting >> 3) & 0b111 # bits 3 - 5
        
        microcode, replacer = microcodeLib.getMicrocodeFromOpcode(opcodeExecuting)
        microcode = microcode[microcodeIndex]
        replacer = replacer[microcodeIndex]
        
        # todo: make the replacer thing be the same as in the microcode specs
        if (replacer >> 1) == 1:
            # show source
            microcode &= 0b110001111111111111111111111
            microcode |= (sourceBits << 22) # move the source bits over so it is "00SSS0000000000000000000000"
        if (replacer >> 0) == 1:
            # write dest
            microcode &= 0b111111111111111100011111111
            microcode |= (destBits << 8) # move the destination bits over so it is "0000000000000000DDD00000000"
        
        microcodeIndex += 1
        executeMicrocode(microcode)
        print(microcode, bin(microcode).split("b")[1].zfill(28))
        
        if microcode == 0b001: # all 0s followed by a single 1
            CPU_State = 0
            microcodeIndex = 0

    print(f"""Registers:
W Z : {registers.W_TEMP.getValue()} {registers.Z_TEMP.getValue()} \t {bin(registers.W_TEMP.getValue()).split("b")[1].zfill(8)} {bin(registers.Z_TEMP.getValue()).split("b")[1].zfill(8)}
B C : {registers.B.getValue()} {registers.C.getValue()} \t {bin(registers.B.getValue()).split("b")[1].zfill(8)} {bin(registers.C.getValue()).split("b")[1].zfill(8)}
D E : {registers.D.getValue()} {registers.E.getValue()} \t {bin(registers.D.getValue()).split("b")[1].zfill(8)} {bin(registers.E.getValue()).split("b")[1].zfill(8)}
H L : {registers.H.getValue()} {registers.L.getValue()} \t {bin(registers.H.getValue()).split("b")[1].zfill(8)} {bin(registers.L.getValue()).split("b")[1].zfill(8)}
A F : {registers.A.getValue()} {registers.FLAGS.getValue()} \t {bin(registers.A.getValue()).split("b")[1].zfill(8)} {bin(registers.FLAGS.getValue()).split("b")[1].zfill(8)}
S P : {registers.read16Bits(registers.SP_1, registers.SP_2)} \t {bin(registers.read16Bits(registers.SP_1, registers.SP_2)).split("b")[1].zfill(16)}
P C : {registers.read16Bits(registers.PC_1, registers.PC_2)} \t {bin(registers.read16Bits(registers.PC_1, registers.PC_2)).split("b")[1].zfill(16)}
R r : {registers.read16Bits(registers.SAM_ADDR_1, registers.SAM_ADDR_2)} \t {bin(registers.read16Bits(registers.SAM_ADDR_1, registers.SAM_ADDR_2)).split("b")[1].zfill(16)} (SAM Pointer Address)
SAM : {registers.M.getValue()} \t {bin(registers.M.getValue()).split("b")[1].zfill(8)} (Dereferenced Pointer of the above address in SAM)

{holdClockStatus=}
Opcode={hex(registers.INSTRUCTION.getValue())}
""")
    

