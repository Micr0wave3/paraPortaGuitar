// Which audio oscillator runs for a sample rate: X1 24.576 MHz (48 kHz family) or X2 22.5792 MHz
// (44.1 kHz family). Their outputs are wired together, so the running one is always switched off
// before the other is switched on.
#ifndef OSC_H
#define OSC_H

#ifdef __XC__
void osc_plan(unsigned rate, unsigned &en48, unsigned &en44, int &step_off_first);
#else
void osc_plan(unsigned rate, unsigned *en48, unsigned *en44, int *step_off_first);
#endif

#endif
