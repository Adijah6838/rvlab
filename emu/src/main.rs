use std::io::Write;
use std::{env, fs, process};

const RAM_SIZE: usize = 64 * 1024;
const UART_TX: u32 = 0x1000_0000;
const UART_RX: u32 = 0x1000_0004;

#[derive(Debug)]
enum Fault { Illegal, Misaligned, Bus }

struct Cpu {
    x: [u32; 32], pc: u32, ram: Vec<u8>,
    cycles: u64, instret: u64, min_sp: u32,
    out: Vec<u8>, inp: Vec<u8>, inp_pos: usize,
}

impl Cpu {
    fn wr(&mut self, rd: usize, v: u32) { if rd != 0 { self.x[rd] = v; } }

    fn fetch(&self) -> Result<u32, Fault> {
        if self.pc % 4 != 0 { return Err(Fault::Misaligned); }
        let p = self.pc as usize;
        if p + 4 > RAM_SIZE { return Err(Fault::Bus); }
        Ok(u32::from_le_bytes([self.ram[p], self.ram[p + 1], self.ram[p + 2], self.ram[p + 3]]))
    }

    fn load(&mut self, addr: u32, size: u32) -> Result<u32, Fault> {
        if addr == UART_RX && size == 4 {
            let v = if self.inp_pos < self.inp.len() { self.inp[self.inp_pos] as u32 } else { 0xFFFF_FFFF };
            if self.inp_pos < self.inp.len() { self.inp_pos += 1; }
            return Ok(v);
        }
        if addr % size != 0 { return Err(Fault::Misaligned); }
        let a = addr as usize;
        if a.checked_add(size as usize).map_or(true, |e| e > RAM_SIZE) { return Err(Fault::Bus); }
        let mut v = 0u32;
        for i in 0..size as usize { v |= (self.ram[a + i] as u32) << (8 * i); }
        Ok(v)
    }

    fn store(&mut self, addr: u32, size: u32, val: u32) -> Result<(), Fault> {
        if addr == UART_TX { self.out.push(val as u8); return Ok(()); }
        if addr % size != 0 { return Err(Fault::Misaligned); }
        let a = addr as usize;
        if a.checked_add(size as usize).map_or(true, |e| e > RAM_SIZE) { return Err(Fault::Bus); }
        for i in 0..size as usize { self.ram[a + i] = (val >> (8 * i)) as u8; }
        Ok(())
    }

    fn step(&mut self) -> Result<Option<u32>, Fault> {
        let ins = self.fetch()?;
        let opcode = ins & 0x7f;
        let rd = ((ins >> 7) & 31) as usize;
        let f3 = (ins >> 12) & 7;
        let rs1 = ((ins >> 15) & 31) as usize;
        let rs2 = ((ins >> 20) & 31) as usize;
        let f7 = ins >> 25;
        let imm_i = (ins as i32) >> 20;
        let imm_s = (((ins as i32) >> 25) << 5) | ((ins >> 7) & 31) as i32;
        let imm_b = (((ins as i32) >> 31) << 12) | (((ins >> 7) & 1) << 11) as i32
            | (((ins >> 25) & 0x3f) << 5) as i32 | (((ins >> 8) & 0xf) << 1) as i32;
        let imm_u = ins & 0xffff_f000;
        let imm_j = (((ins as i32) >> 31) << 20) | (ins & 0xff000) as i32
            | (((ins >> 20) & 1) << 11) as i32 | (((ins >> 21) & 0x3ff) << 1) as i32;
        let (a, b) = (self.x[rs1], self.x[rs2]);
        let mut next = self.pc.wrapping_add(4);
        let mut cost = 1u64;
        let mut exit = None;
        match opcode {
            0x33 => {
                let v = if f7 == 1 {
                    cost = match f3 { 0 => 3, 5 | 7 => 8, _ => return Err(Fault::Illegal) };
                    match f3 {
                        0 => a.wrapping_mul(b),
                        5 => if b == 0 { u32::MAX } else { a / b },
                        _ => if b == 0 { a } else { a % b },
                    }
                } else {
                    match (f3, f7) {
                        (0, 0) => a.wrapping_add(b), (0, 0x20) => a.wrapping_sub(b),
                        (1, 0) => a << (b & 31), (2, 0) => ((a as i32) < (b as i32)) as u32,
                        (3, 0) => (a < b) as u32, (4, 0) => a ^ b,
                        (5, 0) => a >> (b & 31), (5, 0x20) => ((a as i32) >> (b & 31)) as u32,
                        (6, 0) => a | b, (7, 0) => a & b,
                        _ => return Err(Fault::Illegal),
                    }
                };
                self.wr(rd, v);
            }
            0x13 => {
                let imm = imm_i as u32;
                let sh = imm & 31;
                let v = match f3 {
                    0 => a.wrapping_add(imm), 2 => ((a as i32) < imm_i) as u32, 3 => (a < imm) as u32,
                    4 => a ^ imm, 6 => a | imm, 7 => a & imm,
                    1 if f7 == 0 => a << sh,
                    5 if f7 == 0 => a >> sh,
                    5 if f7 == 0x20 => ((a as i32) >> sh) as u32,
                    _ => return Err(Fault::Illegal),
                };
                self.wr(rd, v);
            }
            0x03 => {
                cost = 2;
                let addr = a.wrapping_add(imm_i as u32);
                let v = match f3 { 2 => self.load(addr, 4)?, 4 => self.load(addr, 1)?, _ => return Err(Fault::Illegal) };
                self.wr(rd, v);
            }
            0x23 => {
                cost = 2;
                let addr = a.wrapping_add(imm_s as u32);
                match f3 { 2 => self.store(addr, 4, b)?, 0 => self.store(addr, 1, b)?, _ => return Err(Fault::Illegal) }
            }
            0x63 => {
                let take = match f3 {
                    0 => a == b, 1 => a != b, 4 => (a as i32) < (b as i32), 5 => (a as i32) >= (b as i32),
                    6 => a < b, 7 => a >= b, _ => return Err(Fault::Illegal),
                };
                if take { next = self.pc.wrapping_add(imm_b as u32); cost = 2; }
            }
            0x6f => { cost = 2; let link = next; next = self.pc.wrapping_add(imm_j as u32); self.wr(rd, link); }
            0x67 => {
                if f3 != 0 { return Err(Fault::Illegal); }
                cost = 2; let link = next;
                next = a.wrapping_add(imm_i as u32) & !1;
                self.wr(rd, link);
            }
            0x37 => self.wr(rd, imm_u),
            0x17 => self.wr(rd, self.pc.wrapping_add(imm_u)),
            0x73 => {
                if ins == 0x73 && self.x[17] == 93 { exit = Some(self.x[10]); } else { return Err(Fault::Illegal); }
            }
            _ => return Err(Fault::Illegal),
        }
        self.pc = next; self.cycles += cost; self.instret += 1;
        if self.x[2] < self.min_sp { self.min_sp = self.x[2]; }
        Ok(exit)
    }
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let opt = |k: &str| a.iter().position(|x| x == k).and_then(|i| a.get(i + 1)).cloned();
    let prog = fs::read(&a[1]).unwrap_or_else(|e| { eprintln!("{e}"); process::exit(2) });
    if prog.len() > RAM_SIZE { eprintln!("program too large"); process::exit(2); }
    let inp = opt("--input").map(|p| fs::read(p).unwrap()).unwrap_or_default();
    let max: u64 = opt("--max-cycles").map_or(10_000_000, |s| s.parse().unwrap());
    let mut ram = vec![0u8; RAM_SIZE];
    ram[..prog.len()].copy_from_slice(&prog);
    let mut cpu = Cpu { x: [0; 32], pc: 0, ram, cycles: 0, instret: 0, min_sp: 0, out: vec![], inp, inp_pos: 0 };
    cpu.x[2] = RAM_SIZE as u32;
    cpu.min_sp = cpu.x[2];
    let mut trace = opt("--trace").map(|p| std::io::BufWriter::new(fs::File::create(p).unwrap()));
    let (mut exit, mut fault) = (0u32, None::<&str>);
    loop {
        if cpu.cycles >= max { fault = Some("max_cycles"); break; }
        if let Some(t) = trace.as_mut() {
            if let Ok(i) = cpu.fetch() { writeln!(t, "{:08x} {:08x}", cpu.pc, i).unwrap(); }
        }
        match cpu.step() {
            Ok(Some(code)) => { exit = code; break; }
            Ok(None) => {}
            Err(f) => {
                fault = Some(match f { Fault::Illegal => "illegal", Fault::Misaligned => "misaligned", Fault::Bus => "bus" });
                break;
            }
        }
    }
    let regs: Vec<String> = cpu.x.iter().map(|v| v.to_string()).collect();
    let hex: String = cpu.out.iter().map(|b| format!("{:02x}", b)).collect();
    let f = fault.map_or("null".to_string(), |s| format!("\"{s}\""));
    println!("{{\"exit\":{},\"fault\":{},\"cycles\":{},\"instret\":{},\"min_sp\":{},\"output\":\"{}\",\"regs\":[{}]}}",
             exit, f, cpu.cycles, cpu.instret, cpu.min_sp, hex, regs.join(","));
}
