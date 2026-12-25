
class MemorySAM:
    def __init__(self, addressBits: int=8):
        self.data: bytearray = bytearray(2 ** addressBits)
        self.address = 0
    
    def read(self) -> int:
        return self.data[self.address]
    
    def write(self, value: int=0) -> None:
        self.data[self.address] = (value & 0b1111_1111)
    
    def getAddress(self) -> int: return self.address
    def isAddressEq(self, compare: int=0) -> bool: return (compare==self.getAddress())
    
    def clockTick(self):
        self.address += 1
        self.address %= len(self.data)

