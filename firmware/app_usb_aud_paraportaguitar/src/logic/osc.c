#include "osc.h"

void osc_plan(unsigned rate, unsigned *en48, unsigned *en44, int *step_off_first)
{
    int fam44 = rate != 0 && (rate % 11025u) == 0 && (rate % 8000u) != 0;
    *en44 = fam44 ? 1u : 0u;
    *en48 = fam44 ? 0u : 1u;
    *step_off_first = 1;
}
