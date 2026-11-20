* auto-generated from the same data as lm386_preamp.asc
.include ../ltspice/LM386.lib
.param vol=1 lvl=0.5 gpos=0 Rvol=10k
.model 1N4148 D(Is=2.52n Rs=0.568 N=1.752 Cjo=4p M=0.4 tt=20n Bv=100)
Vgtr SRC 0 SIN(0 0.1 440) AC 1
Rpu SRC P1 6.5k
Lpu P1 IN 2.5
Ccab IN 0 470p
RV1a IN VW {Rvol*(1-vol)+1}
RV1b VW 0 {Rvol*vol+1}
C3 G1 GX 10u
RV2 GX G8 {1k*(1-gpos)+1}
C4 BYP 0 10u
R1 OUT ZB 10
C2 ZB 0 47n
C6 OUT OAC 220u
RV3a OAC OW {10k*(1-lvl)+1}
RV3b OW 0 {10k*lvl+1}
Rkatana OW 0 1Meg
V1 VIN 0 9 
D1 VIN V9 1N4148
C5 V9 0 10u
C1 V9 0 100n
XU1 G1 0 VW 0 OUT V9 BYP G8 LM386
