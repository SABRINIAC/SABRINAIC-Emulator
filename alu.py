from bus import EightBitDataBus
from registers import EightBitRegister


class ALUManager:
    def __init__(self, input1Reg: EightBitRegister=None, input2Reg: EightBitRegister=None, flagsReg: EightBitRegister=None):
        self.aluBus = EightBitDataBus()
        
        self.flags = flagsReg
        self.throughCarry = False
        
        self.input1Reg: EightBitRegister = input1Reg
        self.input2Reg: EightBitRegister = input2Reg
        self.data = 0b0000_0000
        
        # These are not *real* registers, just the output holder for each ALU component
        self.adder = EightBitRegister()
        self.subtractor = EightBitRegister()
        self.ANDer = EightBitRegister()
        self.XORer = EightBitRegister()
        self.ORer = EightBitRegister()
        self.NOTer = EightBitRegister()
        self.rotateLeft = EightBitRegister()
        self.rotateRight = EightBitRegister()

    def read(self) -> int:
        return self.data

    def write(self) -> None:
        self.updateComponentValues() # update the component values before writing
        self.data = (self.aluBus.getBusValue() & 0b1111_1111)

    def updateComponentValues(self):
        val1 = self.input1Reg.getValue()
        val2 = self.input2Reg.getValue()
        
        # TODO: Make it update the flags
        self.adder.write( val1 + val2 )
        self.subtractor.write( val1 - val2 )
        self.ANDer.write( val1 & val2 )
        self.XORer.write( val1 ^ val2 )
        self.ORer.write( val1 | val2 )
        
        # TODO: Make a rotate left and right that changes if we're going through the carry flag
        #self.throughCarry
        #self.rotateLeft.write( val1 | val2 )
        #self.rotateRight.write( val1 | val2 )
        
        # TODO: Make the NOT work for the accumulator (val1). Going through the binary data as a string and inverting them and then converting back to an int
        #self.NOTer.write( ~val1 )
    

    def setRegStateOnAluBus(self, reg: EightBitRegister, state: bool = False) -> None:
        self.aluBus.setRegisterState(reg, state)


