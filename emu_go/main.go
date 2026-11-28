package main

import (
	"encoding/hex"
	"fmt"
	"os"
)

const RAM_SIZE = 64 * 1024
const UART_TX = 0x10000000
const UART_RX = 0x10000004

type Cpu struct {
	x       [32]uint32
	pc      uint32
	ram     []byte
	cycles  uint64
	instret uint64
	minSp   uint32
	out     []byte
	inp     []byte
	inpPos  int
}

func (c *Cpu) wr(rd int, v uint32) {
	if rd != 0 {
		c.x[rd] = v
	}
}

func (c *Cpu) fetch() (uint32, string) {
	if c.pc%4 != 0 {
		return 0, "misaligned"
	}
	p := int(c.pc)
	if p+4 > RAM_SIZE {
		return 0, "bus"
	}
	return uint32(c.ram[p]) | uint32(c.ram[p+1])<<8 | uint32(c.ram[p+2])<<16 | uint32(c.ram[p+3])<<24, ""
}

func (c *Cpu) load(addr uint32, size uint32) (uint32, string) {
	if addr == UART_RX && size == 4 {
		var v uint32 = 0xFFFFFFFF
		if c.inpPos < len(c.inp) {
			v = uint32(c.inp[c.inpPos])
			c.inpPos++
		}
		return v, ""
	}
	if addr%size != 0 {
		return 0, "misaligned"
	}
	a := int(addr)
	if a < 0 || a+int(size) > RAM_SIZE {
		return 0, "bus"
	}
	var v uint32
	for i := uint32(0); i < size; i++ {
		v |= uint32(c.ram[a+int(i)]) << (8 * i)
	}
	return v, ""
}

func (c *Cpu) store(addr uint32, size uint32, val uint32) string {
	if addr == UART_TX {
		c.out = append(c.out, byte(val))
		return ""
	}
	if addr%size != 0 {
		return "misaligned"
	}
	a := int(addr)
	if a < 0 || a+int(size) > RAM_SIZE {
		return "bus"
	}
	for i := uint32(0); i < size; i++ {
		c.ram[a+int(i)] = byte((val >> (8 * i)) & 0xFF)
	}
	return ""
}

func (c *Cpu) step() (bool, uint32, string) {
	ins, ferr := c.fetch()
	if ferr != "" {
		return false, 0, ferr
	}
	opcode := ins & 0x7F
	rd := int((ins >> 7) & 31)
	f3 := (ins >> 12) & 7
	rs1 := int((ins >> 15) & 31)
	rs2 := int((ins >> 20) & 31)
	f7 := ins >> 25
	immI := int32(ins) >> 20
	immS := ((int32(ins) >> 25) << 5) | int32((ins>>7)&31)
	immB := ((int32(ins) >> 31) << 12) | (int32((ins>>7)&1) << 11) | (int32((ins>>25)&0x3F) << 5) | (int32((ins>>8)&0xF) << 1)
	immU := ins & 0xFFFFF000
	immJ := ((int32(ins) >> 31) << 20) | int32(ins&0xFF000) | (int32((ins>>20)&1) << 11) | (int32((ins>>21)&0x3FF) << 1)
	a := c.x[rs1]
	b := c.x[rs2]
	next := c.pc + 4
	var cost uint64 = 1
	var exitVal uint32
	hasExit := false
	switch opcode {
	case 0x33:
		if f7 == 1 {
			if f3 == 0 {
				cost = 3
			} else if f3 == 5 || f3 == 7 {
				cost = 8
			} else {
				return false, 0, "illegal"
			}
			var v uint32
			switch f3 {
			case 0:
				v = a * b
			case 5:
				if b == 0 {
					v = 0xFFFFFFFF
				} else {
					v = a / b
				}
			default:
				if b == 0 {
					v = a
				} else {
					v = a % b
				}
			}
			c.wr(rd, v)
		} else {
			var v uint32
			ok := true
			switch {
			case f3 == 0 && f7 == 0:
				v = a + b
			case f3 == 0 && f7 == 0x20:
				v = a - b
			case f3 == 1 && f7 == 0:
				v = a << (b & 31)
			case f3 == 2 && f7 == 0:
				v = boolToU32(int32(a) < int32(b))
			case f3 == 3 && f7 == 0:
				v = boolToU32(a < b)
			case f3 == 4 && f7 == 0:
				v = a ^ b
			case f3 == 5 && f7 == 0:
				v = a >> (b & 31)
			case f3 == 5 && f7 == 0x20:
				v = uint32(int32(a) >> (b & 31))
			case f3 == 6 && f7 == 0:
				v = a | b
			case f3 == 7 && f7 == 0:
				v = a & b
			default:
				ok = false
			}
			if !ok {
				return false, 0, "illegal"
			}
			c.wr(rd, v)
		}
	case 0x13:
		imm := uint32(immI)
		sh := imm & 31
		var v uint32
		ok := true
		switch f3 {
		case 0:
			v = a + imm
		case 2:
			v = boolToU32(int32(a) < immI)
		case 3:
			v = boolToU32(a < imm)
		case 4:
			v = a ^ imm
		case 6:
			v = a | imm
		case 7:
			v = a & imm
		case 1:
			if f7 == 0 {
				v = a << sh
			} else {
				ok = false
			}
		case 5:
			if f7 == 0 {
				v = a >> sh
			} else if f7 == 0x20 {
				v = uint32(int32(a) >> sh)
			} else {
				ok = false
			}
		default:
			ok = false
		}
		if !ok {
			return false, 0, "illegal"
		}
		c.wr(rd, v)
	case 0x03:
		cost = 2
		addr := a + uint32(immI)
		var v uint32
		var ferr string
		if f3 == 2 {
			v, ferr = c.load(addr, 4)
		} else if f3 == 4 {
			v, ferr = c.load(addr, 1)
		} else {
			return false, 0, "illegal"
		}
		if ferr != "" {
			return false, 0, ferr
		}
		c.wr(rd, v)
	case 0x23:
		cost = 2
		addr := a + uint32(immS)
		var ferr string
		if f3 == 2 {
			ferr = c.store(addr, 4, b)
		} else if f3 == 0 {
			ferr = c.store(addr, 1, b)
		} else {
			return false, 0, "illegal"
		}
		if ferr != "" {
			return false, 0, ferr
		}
	case 0x63:
		var take bool
		ok := true
		switch f3 {
		case 0:
			take = a == b
		case 1:
			take = a != b
		case 4:
			take = int32(a) < int32(b)
		case 5:
			take = int32(a) >= int32(b)
		case 6:
			take = a < b
		case 7:
			take = a >= b
		default:
			ok = false
		}
		if !ok {
			return false, 0, "illegal"
		}
		if take {
			next = c.pc + uint32(immB)
			cost = 2
		}
	case 0x6F:
		cost = 2
		link := next
		next = c.pc + uint32(immJ)
		c.wr(rd, link)
	case 0x67:
		if f3 != 0 {
			return false, 0, "illegal"
		}
		cost = 2
		link := next
		next = (a + uint32(immI)) &^ 1
		c.wr(rd, link)
	case 0x37:
		c.wr(rd, immU)
	case 0x17:
		c.wr(rd, c.pc+immU)
	case 0x73:
		if ins == 0x73 && c.x[17] == 93 {
			exitVal = c.x[10]
			hasExit = true
		} else {
			return false, 0, "illegal"
		}
	default:
		return false, 0, "illegal"
	}
	c.pc = next
	c.cycles += cost
	c.instret++
	if c.x[2] < c.minSp {
		c.minSp = c.x[2]
	}
	return hasExit, exitVal, ""
}

func boolToU32(v bool) uint32 {
	if v {
		return 1
	}
	return 0
}

func opt(args []string, k string) (string, bool) {
	for i, x := range args {
		if x == k && i+1 < len(args) {
			return args[i+1], true
		}
	}
	return "", false
}

func main() {
	args := os.Args
	if len(args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: emu <prog.bin> [--input f] [--max-cycles N] [--trace f]")
		os.Exit(2)
	}
	prog, err := os.ReadFile(args[1])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	if len(prog) > RAM_SIZE {
		fmt.Fprintln(os.Stderr, "program too large")
		os.Exit(2)
	}
	var inp []byte
	if p, ok := opt(args, "--input"); ok {
		inp, _ = os.ReadFile(p)
	}
	var max uint64 = 10000000
	if s, ok := opt(args, "--max-cycles"); ok {
		fmt.Sscanf(s, "%d", &max)
	}
	var trace *os.File
	if p, ok := opt(args, "--trace"); ok {
		trace, _ = os.Create(p)
		defer trace.Close()
	}
	ram := make([]byte, RAM_SIZE)
	copy(ram, prog)
	cpu := &Cpu{ram: ram, inp: inp}
	cpu.x[2] = RAM_SIZE
	cpu.minSp = cpu.x[2]
	var exitVal uint32
	var fault string
	for {
		if cpu.cycles >= max {
			fault = "max_cycles"
			break
		}
		if trace != nil {
			if ins, ferr := cpu.fetch(); ferr == "" {
				fmt.Fprintf(trace, "%08x %08x\n", cpu.pc, ins)
			}
		}
		hasExit, code, ferr := cpu.step()
		if ferr != "" {
			fault = ferr
			break
		}
		if hasExit {
			exitVal = code
			break
		}
	}
	regs := ""
	for i, v := range cpu.x {
		if i > 0 {
			regs += ","
		}
		regs += fmt.Sprintf("%d", v)
	}
	f := "null"
	if fault != "" {
		f = fmt.Sprintf("%q", fault)
	}
	fmt.Printf("{\"exit\":%d,\"fault\":%s,\"cycles\":%d,\"instret\":%d,\"min_sp\":%d,\"output\":\"%s\",\"regs\":[%s]}\n", exitVal, f, cpu.cycles, cpu.instret, cpu.minSp, hex.EncodeToString(cpu.out), regs)
}
