"""
# Microcode instructions:
W - Showing output
Z - Showing output
B - Showing output
C - Showing output
D - Showing output
E - Showing output
H - Showing output
L - Showing output
A - Showing output
M - Showing output
ALU - Showing output
FLAGS - Showing output
SP1 - Showing output
SP2 - Showing output
PC1 - Showing output
PC2 - Showing output
Adder - Showing output
Subtractor - Showing output
AND - Showing output
XOR - Showing output
OR - Showing output
NOT - Showing output
RotR - Showing output
RotL - Showing output

W - Do write
Z - Do write
B - Do write
C - Do write
D - Do write
E - Do write
H - Do write
L - Do write
A - Do write
M - Do Write
ALU - Do write
FLAGS - Do write
SP1 - Do write
SP2 - Do write
PC1 - Do write
PC2 - Do write

U = ALU
F = FLAGS
s, p = SP1, SP2
P, C = PC1, PC2
k = hold clock until memory address equals (clock still runs to increment the address in SAM but no data is processed until they're equal)
i = Increment PC if set

WZBCDEHLAMUFspPC+-&^|!><WZBCDEHLAMUFspPCki (42 bits)

! Notice
We can possibly remove the FLAGS bits (showing output & do write) if we can't find a good reason to have them.
- They seem to only be used for the jumps and are only written by the ALU no the main data bus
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
    0b000000000100000000000000000000000000000011, # m output enabled, hold clock, increment pc
    0b000000000000000000000000000000000000000111, # pc2 do write, hold clock, increment pc
    0b000000000000000000000000000000000000001000, # pc1 do write
    0b000000000000000000000000000000000000000001, # increment pc (..01)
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
    0b000000000100000000000000000000000000000011, # m output enabled, hold clock, increment pc
    0b000000000100000000000000001000000000000000, # b do write
    0b000000000000000000000000000000000000000001, # m output disabled, increment pc (..01)
]

# LDAX (B D)

# LDA a16

# MOV ([B C D E H L M A], [B C D E H L M A] but not M,M)
microcodeData["MOV D,A"] = [
    0b000000001000000000000000000000000000000000, # a output enabled
    0b000000001000000000000000000010000000000000, # d do write
    0b000000000000000000000000000000000000000001, # a output disabled ; increment pc (..01)
]

## 8bit Arithmetic
# INR (B D H M C E L A)

# DCR (B D HM C E L A)

# RRC

# RAR

# CMA

# CMC

# ADD (B C D E H L M A)

microcodeData["ADD B"] = [
    0b001000000000000010000000000000000000000000, # b output enabled ; adder output enabled
    0b001000000000000010000000000000000010000000, # alu do write
    0b000000000010000010000000000000000000000000, # b output disabled ; alu output enabled
    0b000000000010000010000000000000001000000000, # a write
    0b000000000000000000000000000000000000000001, # alu output disabled ; adder output disabled ; increment pc (..01)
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


def getMicrocodeFromOpcode(opcode) -> list[int]:
    if opcode == 0x06:
        return microcodeData["MVI B"]
    
    if opcode == 0x80:
        return microcodeData["ADD B"]

    if opcode == 0x57:
        return microcodeData["MOV D,A"]
    
    if opcode == 0xc3:
        return microcodeData["JMP"]
    
    return []

