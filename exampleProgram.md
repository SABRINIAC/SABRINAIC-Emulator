MVI B, 0x02 (B=2) [2 bytes]
ADD B # A += B (A=2) [1 byte]
MOV D, A # D = A [1 byte]
JMP 0x02 0x00 (PC=0x0002) [3 bytes]

06 02 80 57 C3 02 00

