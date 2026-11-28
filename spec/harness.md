# RVLAB Grading Harness Specification

## 1. Test Execution Flow
1. The Python assembler compiles the `.s` submission into a flat binary.
2. The Emulator loads the binary at `0x00000000`, sets `pc=0`, `sp=0x00010000`.
3. The Emulator sets up test arguments in `a0` and `a1` (see Task ABI).
4. The Emulator runs until the Halt MMIO register (`0x10000008`) is written, a fault occurs, or a cycle limit is reached.

## 2. Task ABI (Application Binary Interface)
Every firmware submission acts as a function taking arguments and returning a value:
- **Arguments:**
  - `a0` (`x10`) = Pointer to input data (or the first integer input).
  - `a1` (`x11`) = Length of input data (or the second integer input).
- **Return Value:**
  - `a0` (`x10`) = Result code or output value *upon graceful halt*.

## 3. Verification Checks (Grader)
The grader validates the emulator's execution trace against the following objective metrics:
1. **Correctness:** Does the returned `a0` match the expected value? (Or does the UART TX output match the expected string?)
2. **ABI Discipline:** Are the callee-saved registers (`s0`-`s11`, `sp`) restored to their exact reset/initial values by the time the program halts? 
   - *Exception:* The `sp` must be exactly `0x00010000` upon halt (i.e., all pushed data must be popped).
3. **Cycle Budget:** Did the program complete in under `N` cycles? (Prevents brute-force algorithms).
4. **Stack Depth:** The emulator tracks the lowest address `sp` reaches. It must not exceed the predefined stack budget (e.g., 256 bytes).
5. **Hang/Fault:** Did the program write to the Halt register? If it ran out of cycles or triggered a fault, it receives a failing grade with a diagnosis.