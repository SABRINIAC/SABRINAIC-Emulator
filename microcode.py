"""
# Microcode instructions:
W - Showing output
Z - Showing output
a - Show register select (1/3)
b - Show register select (2/3)
c - Show register select (3/3) - These 3 bits decodes into one of the 8 registers; B C D E H L M A, in that order
d - Showing selected register
ALU - Showing output
FLAGS - Showing output
S - Show register select (1/3)
P - Show register select (2/3) - These 2 bits decodes into one of the 4 registers; SP1 SP2 PC1 PC2, SAM1, SAM2, OPCODE, in that order ; the 3rd bit is not used as we don't show the SAM address register to the bus
C - Showing selected register
M - Selected math unit (1/3)
T - Selected math unit (2/3)
H - Selected math unit (3/3) - These 3 bits decodes into one of the 8 math units; Adder Subtractor AND XOR OR NOT RotR RotL, in that order

W - Do write
Z - Do write
a - Write register select (1/3)
b - Write register select (2/3)
c - Write register select (3/3)
d - Do write selected register
ALU - Do write
FLAGS - Do write
S - Write register select (1/3)
P - Write register select (2/3)
A - Write register select (3/3) - For the SAM address & opcode registers. We only write to them, never put them on the bus
C - Do write selected register
k = hold clock until memory address equals (clock still runs to increment the address in SAM but no data is processed until they're equal)
i = Increment PC if set

U = ALU
F = FLAGS

WZabcdUFSPCMTHWZabcdUFSPACki

! Notice
We can possibly remove the FLAGS bits (showing output & do write) if we can't find a good reason to have them.
- They seem to only be used for the jumps and are only written by the ALU no the main data bus

For the replacer this is the format:
s - Override showing?
D - is it the destination bits (3-5)?
w - Override do write?
D - is it the destination bits (3-5)?

sDwD
"""

microcodeData: dict[list[int]] = {}

## Misc/Control
# NOP

# HLT

# OUT (d8)

# IN (d8)

# DI

# EI


## Jumps/Calls
# RNZ

# RNC

# RPO

# RP

# JNZ (a16)

# JNC (a16)

# JPO (a16)

# JP (a16)

# JMP (a16)
microcodeData["JMP"] = [
    0, # m output enabled, hold clock, increment pc
    0, # pc2 do write, hold clock, increment pc
    0, # pc1 do write
    0, # increment pc (..01)
]

# CNZ (a16)

# CNC (a16)

# CPO (a16)

# CP (a16)

# RST (0 1 2 3 4 5 6 7)

# RZ

# RC

# RPE

# RM

# RET

# PCHL

# JZ (a16)

# JC (a16)

# JPE (a16)

# JM (a16)

# CZ (a16)

# CC (a16)

# CPE (a16)

# CM (a16)

# CALL (a16)


## 8bit Load Store Move
# STAX (B D)

# STA (a16)

# MVI ([B D H M C E L A], d8)
microcodeData["MVI B"] = [
    0b0000000010100000000000000001, # pc1 output enabled, increment pc
    0b0000000010100000000000100100, # sam1 do write
    0b0000000011100000000000000000, # pc2 output enabled (also disables pc1)
    0b0000000011100000000000101100, # sam2 do write
    0b0011010000000000000000000010, # m output enabled, hold clock
    0b0011010000000000000100000000, # b do write
    0b0000000000000000000000000001, # m output disabled, increment pc (..01)
]

# LDAX (B D)

# LDA a16

# MOV ([B C D E H L M A], [B C D E H L M A] but not M,M)
microcodeData["MOV D,A"] = [
    0, # a output enabled
    0, # d do write
    0, # a output disabled ; increment pc (..01)
]

## 8bit Arithmetic
# INR (B D H M C E L A)

# DCR (B D HM C E L A)

# RRC

# RAR

# CMA

# CMC

# ADD (B C D E H L M A)

microcodeData["ADD"] = [
    0, # R output enabled ; adder output enabled
    0, # alu do write
    0, # R output disabled ; alu output enabled
    0, # a write
    0, # alu output disabled ; increment pc (..01)
]
microcodeData["ADD_replace"] = [
    0,
    0,
    0,
    0,
    0,
]

# ADC (B C D E H L M A)

# SUB (B C D E H L M A)

# SBB (B C D E H L M A)

# ANA (B C D E H L M A)

# XRA (B C D E H L M A)

# ORA (B C D E H L M A)

# CMP (B C D E H L M A)

# ADI (d8)

# SUI (d8)

# ANI (d8)

# ORI (d8)

# ACI (d8)

# SBI (d8)

# XRI (d8)

# CPI (d8)


## 16bit Load Store Move
# LXI (B D H SP)

# SHLD (a16)

# LHLD (a16)

# POP (B D H PSW)

# PUSH (B D H PSW)

# XTHL

# SPHL

# XCHG


## 16bit Arithmetic
# INX (B D H SP)

# DAD (B D H SP)

# DCX (B D H SP)



# Each microinstruction here has a "replacer" argument that will replace the microinstruction bits with the one from the opcode
# The actual machine will have wires connecting them so we don't need to worry about this "replacer" in hardware but is needed for the emulator.
def getMicrocodeFromOpcode(opcode) -> list[int]:
    if opcode == 0x06:
        return (microcodeData["MVI B"], [0,0,0,0,0,0,0])
    
    if opcode == 0x80:
        return (microcodeData["ADD"], microcodeData["ADD_replace"])

    if opcode == 0x57:
        return (microcodeData["MOV D,A"], [0,0,0])
    
    if opcode == 0xc3:
        return (microcodeData["JMP"], [0,0,0,0])

    if opcode == "FETCH":
        return [
            0b0000000010100000000000000000, # pc1 output enabled
            0b0000000010100000000000100100, # sam1 do write
            0b0000000011100000000000000000, # pc2 output enabled (also disables pc1)
            0b0000000011100000000000101100, # sam2 do write
            0b0011010000000000000000000010, # m output enabled, hold clock
            0b0011010000000000000000110100, # opcode do write
            0, # nothing
        ]
    
    return []

