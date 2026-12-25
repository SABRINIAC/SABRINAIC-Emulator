import typing
if typing.TYPE_CHECKING:
    from registers import EightBitRegister

class EightBitDataBus:
    def __init__(self):
        self.registerStates = {}
    
    def setRegisterState(self, reg: EightBitRegister, state:bool=False):
        self.registerStates[reg] = state
    
    def getBusValue(self) -> int:
        connectedRegs: list[EightBitRegister] = self.getConnectedRegisters()
        val: int = 0
        for r in connectedRegs:
            val |= r.getValue()
        
        return (val & 0b1111_1111)
    
    def getConnectedRegisters(self) -> list[EightBitRegister]:
        out = []
        for key in self.registerStates.keys():
            if self.registerStates[key] == False: continue
            out.append(key)
        
        return out