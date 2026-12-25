import typing
if typing.TYPE_CHECKING:
    from bus import EightBitDataBus
    from sam import MemorySAM
    from alu import ALUManager

class RegistersHandler:
    def __init__(self):
        # 8-bits
        self.W_TEMP = EightBitRegister()
        self.Z_TEMP = EightBitRegister()
        self.B = EightBitRegister()
        self.C = EightBitRegister()
        self.D = EightBitRegister()
        self.E = EightBitRegister()
        self.H = EightBitRegister()
        self.L = EightBitRegister()
        self.M = SAMPointerRegister(None, None, None) # Value at the memory location addressed by SAM_ADDR

        self.A = EightBitRegister() # accumulator
        self.A_TEMP = EightBitRegister() # holds the 2nd operand to the ALU
        self.ALU_OUT = ALUSourcedRegister(None) # temporarily holds the result of the accumulator

        self.FLAGS = EightBitRegister()
        self.INSTRUCTION = EightBitRegister()

        # 16-bits (the first register is the high byte, the second is the low byte)
        self.SP_1 = EightBitRegister()
        self.SP_2 = EightBitRegister()
        
        self.PC_1 = EightBitRegister()
        self.PC_2 = EightBitRegister()
        
        self.SAM_ADDR_1 = EightBitRegister()
        self.SAM_ADDR_2 = EightBitRegister()


    @classmethod
    def read16Bits(cls, reg1: EightBitRegister=None, reg2: EightBitRegister=None) -> int:
        return (reg1.getValue() << 8) | reg2.getValue()

    @classmethod
    def write16Bits(cls, reg1: EightBitRegister=None, reg2: EightBitRegister=None, value: int=0) -> None:
        value &= 0b11111111_11111111
        reg1.write( value >> 8 ) # top 8 bits
        reg2.write( value & 0b1111_1111 ) # bottom 8 bits

class EightBitRegister:
    def __init__(self):
        self.data = 0b0000_0000

    def getValue(self) -> int: return self.data
    def setBusState(self, bus: EightBitDataBus, state:bool = False):
        bus.setRegisterState(self, state)

    def write(self, value: int=0) -> None:
        self.data = (value & 0b1111_1111)
    
    def orBits(self, value: int=0) -> None:
        value &= 0b1111_1111
        self.data |= value
    
    def andBits(self, value: int=0) -> None:
        value &= 0b1111_1111
        self.data &= value

class BusRegisterWrapper(EightBitRegister):
    def __init__(self, bus: EightBitDataBus):
        self.bus = bus
    def getValue(self):
        return self.bus.getBusValue()
    def write(self, value = 0): pass # writing is not supported in a bus wrapper



class SAMPointerRegister(EightBitRegister):
    def __init__(self, SAM: MemorySAM, addr1: EightBitRegister=None, addr2: EightBitRegister=None):
        self.SAM = SAM
        self.addr1 = addr1
        self.addr2 = addr2
    
    # Right now im just going to probe & poke the memory directly, but the microcode should already wait if everything is correct
    def getValue(self):
        return self.SAM.data[ RegistersHandler.read16Bits(self.addr1, self.addr2) ]
    def write(self, value = 0):
        self.SAM.data[ RegistersHandler.read16Bits(self.addr1, self.addr2) ] = (value & 0b1111_1111)

class ALUSourcedRegister(EightBitRegister):
    def __init__(self, ALU: ALUManager):
        self.ALU = ALU
    
    def getValue(self):
        return self.ALU.read()
    def write(self, value = 0):
        self.ALU.write()

