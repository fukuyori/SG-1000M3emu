/* Native-step test adapter for emu2413, compiled with a private pinned source.
 * The MIT License (MIT)
 * Copyright (c) 2001-2019 Mitsutaka Okazaki
 * Copyright (C) 2026 Mitsutaka Okazaki
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 * The above copyright notice and this permission notice shall be included in
 * all copies or substantial portions of the Software.
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 * THE SOFTWARE.
 */
#include <inttypes.h>
#include "emu2413.c"

/* One intentional model correction: discard the output of the bank that became
 * inactive at a rhythm-mode transition. The pinned source itself is unchanged.
 * Register/slot/phase/envelope/patch updates remain exactly the reference API's.
 */
static void write_model(OPLL *o, uint32_t reg, uint8_t data) {
  uint8_t before = o->rhythm_mode;
  int i;
  OPLL_writeReg(o, reg, data);
  if (before != o->rhythm_mode) {
    int first = o->rhythm_mode ? 6 : 9;
    int last = o->rhythm_mode ? 9 : 14;
    for (i = first; i < last; ++i) o->ch_out[i] = 0;
  }
}

/* Pointer-free snapshot order follows test_ym2413.py and ym2413-data.fs. */
static size_t snapshot(OPLL *o, int64_t *v, int restore) {
  size_t k = 0;
  int i;
#define V(x) do { if (restore) (x) = v[k]; else v[k] = (int64_t)(x); ++k; } while (0)
  V(o->adr); V(o->test_flag); V(o->slot_key_status); V(o->rhythm_mode);
  V(o->eg_counter); V(o->pm_phase); V(o->am_phase); V(o->lfo_am);
  V(o->noise); V(o->short_noise); V(o->mask); V(o->mix_out[0]);
  for (i = 0; i < 64; ++i) V(o->reg[i]);
  for (i = 0; i < 9; ++i) V(o->patch_number[i]);
  for (i = 0; i < 14; ++i) V(o->ch_out[i]);
  for (i = 0; i < 18; ++i) {
    OPLL_SLOT *s = &o->slot[i];
    uintptr_t pointer = (uintptr_t)s->patch, first = (uintptr_t)o->patch;
    if (pointer < first || pointer >= first + sizeof(o->patch) ||
        (pointer - first) % sizeof(OPLL_PATCH) != 0) exit(3);
    if (s->wave_table != fullsin_table && s->wave_table != halfsin_table) exit(3);
    int64_t patch = (pointer - first) / sizeof(OPLL_PATCH);
    int64_t wave = s->wave_table == halfsin_table;
    V(s->number); V(s->type); V(patch); V(s->output[0]); V(s->output[1]);
    V(s->pg_phase); V(s->pg_out); V(s->pg_keep); V(s->blk_fnum);
    V(s->fnum); V(s->blk); V(s->eg_state); V(s->volume); V(s->key_flag);
    V(s->sus_flag); V(s->tll); V(s->rks); V(s->eg_rate_h); V(s->eg_rate_l);
    V(s->eg_shift); V(s->eg_out); V(s->update_requests); V(wave);
    if (restore) {
      if (patch < 0 || patch >= 38 || wave < 0 || wave > 1) exit(3);
      s->patch = &o->patch[patch]; s->wave_table = wave_table_map[wave];
    }
  }
  for (i = 0; i < 38; ++i) {
    OPLL_PATCH *p = &o->patch[i];
    V(p->TL); V(p->FB); V(p->EG); V(p->ML); V(p->AR); V(p->DR);
    V(p->SL); V(p->RR); V(p->KR); V(p->KL); V(p->AM); V(p->PM); V(p->WS);
  }
#undef V
  return k;
}

int main(int argc, char **argv) {
  FILE *input = argc > 1 ? fopen(argv[1], "r") : stdin;
  OPLL *o = OPLL_new(3579545, 49716);
  int64_t values[1100], saved[1100];
  unsigned a, b, i;
  char command[8], name[1024];
  int have_saved = 0;
  if (!o || !input || o->conv) return 2;
  while (fscanf(input, "%7s", command) == 1) {
    switch (command[0]) {
    case 'P': OPLL_delete(o); o = OPLL_new(3579545, 49716); break;
    case 'R': OPLL_reset(o); break;
    case 'W': if (fscanf(input, "%u%u", &a, &b) != 2) return 2;
      write_model(o, a, (uint8_t)b); break;
    case 'U': if (fscanf(input, "%u%u", &a, &b) != 2) return 2;
      OPLL_writeReg(o, a, (uint8_t)b); break; /* unadjusted symptom probe only */
    case 'I': if (fscanf(input, "%u%u", &a, &b) != 2) return 2;
      if (a & 1) write_model(o, o->adr, (uint8_t)b);
      else OPLL_writeIO(o, a, (uint8_t)b);
      break;
    case 'M': if (fscanf(input, "%u", &a) != 1) return 2; o->mask = a; break;
    case 'C': if (fscanf(input, "%u%u%u", &a, &b, &i) != 3) return 2;
      o->eg_counter = a; o->pm_phase = b; o->am_phase = (int32_t)i; break;
    case 'S': if (fscanf(input, "%u", &a) != 1) return 2;
      printf("PCM");
      for (i = 0; i < a; ++i) { update_output(o); mix_output(o); printf(" %d", o->mix_out[0]); }
      puts(""); break;
    case 'H': {
      uint64_t hash = UINT64_C(0xcbf29ce484222325);
      if (fscanf(input, "%u", &a) != 1) return 2;
      for (i = 0; i < a; ++i) {
        uint16_t sample;
        update_output(o); mix_output(o); sample = (uint16_t)o->mix_out[0];
        hash = (hash ^ (sample & 255)) * UINT64_C(0x100000001b3);
        hash = (hash ^ (sample >> 8)) * UINT64_C(0x100000001b3);
      }
      printf("HASH %" PRId64 "\n", (int64_t)hash); break;
    }
    case 'D': { size_t n = snapshot(o, values, 0), j;
      printf("STATE"); for (j = 0; j < n; ++j) printf(" %" PRId64, values[j]); puts(""); break; }
    case 'T':
      if (fscanf(input, "%u", &a) != 1) return 2;
      printf("TABLE");
#define TABLE(t, n) for (i = 0; i < (n); ++i) printf(" %d", (int)(t)[i])
      switch (a) {
      case 0: TABLE(exp_table, 256); break;
      case 1: TABLE(fullsin_table, 1024); break;
      case 2: TABLE(halfsin_table, 1024); break;
      case 3: TABLE(((int8_t *)pm_table), 64); break;
      case 4: TABLE(am_table, 210); break;
      case 5: TABLE(((uint8_t *)eg_step_tables), 32); break;
      case 6: TABLE(ml_table, 16); break;
      case 7: TABLE(((uint16_t *)tll_table), 512); break;
      case 8: TABLE(((int32_t *)rks_table), 32); break;
      case 9: TABLE(default_inst[0], 152); break;
      default: return 2;
      }
#undef TABLE
      puts(""); break;
    case 'B': snapshot(o, saved, 0); have_saved = 1; break;
    case 'A': if (!have_saved) return 2; snapshot(o, saved, 1); break;
    case 'F': case 'L': {
      FILE *file;
      size_t n = snapshot(o, values, 0), j;
      if (fscanf(input, " %1023[^\r\n]", name) != 1) return 2;
      file = fopen(name, command[0] == 'F' ? "w" : "r"); if (!file) return 2;
      for (j = 0; j < n; ++j) {
        if (command[0] == 'F') fprintf(file, "%" PRId64 "\n", values[j]);
        else if (fscanf(file, "%" SCNd64, &values[j]) != 1) return 2;
      }
      fclose(file); if (command[0] == 'L') snapshot(o, values, 1); break;
    }
    default: return 2;
    }
  }
  puts("REFERENCE-DONE"); OPLL_delete(o); if (input != stdin) fclose(input); return 0;
}
