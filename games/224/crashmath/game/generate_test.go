package game

import (
	"errors"
	"math"
	"testing"

	"crashmath/entity/setting"
)

type sequence struct {
	values []uint64
	used   int
	err    error
	failAt int
}

func (s *sequence) Uint64() (uint64, error) {
	if s.err != nil && s.used == s.failAt {
		return 0, s.err
	}
	if s.used >= len(s.values) {
		return 0, errors.New("sequence exhausted")
	}
	v := s.values[s.used]
	s.used++
	return v, nil
}

const maxR = uint64(1)<<randomBits - 1

func rBits(r uint64) uint64 { return r << (64 - randomBits) }

const (
	never  = math.MaxUint64 // U ≈ 1, never below a trigger probability
	always = 0              // U = 0, always below a positive trigger probability
)

func cfg0970() setting.VersionSetting {
	return setting.VersionSetting{
		MinEndRate: 1,
		MaxEndRate: 500_007.15,
		RTP:        0.97,
		GuaranteeRTPs: []setting.GuaranteeRTP{
			{Multiplier: 50, RTP: 0.96},
			{Multiplier: 100, RTP: 0.93},
			{Multiplier: 500, RTP: 0.90},
			{Multiplier: 1000, RTP: 0.80},
		},
	}
}

func TestGenerateDeterministicVectors(t *testing.T) {
	cfg1050 := cfg0970()
	cfg1050.RTP = 1.05
	cfg1050.GuaranteeRTPs = []setting.GuaranteeRTP{
		{Multiplier: 50, RTP: 1.04},
		{Multiplier: 100, RTP: 1.01},
		{Multiplier: 500, RTP: 0.98},
		{Multiplier: 1000, RTP: 0.88},
	}

	cases := []struct {
		name  string
		cfg   setting.VersionSetting
		draws []uint64
		want  float64
		used  int
	}{
		{"r=0 below 1 becomes instant crash", cfg0970(), []uint64{rBits(0)}, 1, 1},
		{"r=0 at rtp above 1 keeps rtp", cfg1050, []uint64{rBits(0)}, 1.05, 1},
		{"r=2^49 doubles rtp, no tier draw", cfg0970(), []uint64{rBits(1 << 49)}, 1.94, 1},
		{"low 14 bits ignored", cfg0970(), []uint64{rBits(1<<49) | (1<<14 - 1)}, 1.94, 1},
		{"max r capped, no tier triggers", cfg0970(), []uint64{rBits(maxR), never, never, never, never}, 500_007.15, 5},
		{"max r, first tier triggers", cfg0970(), []uint64{rBits(maxR), always}, 50, 2},
		{"max r, last tier triggers", cfg0970(), []uint64{rBits(maxR), never, never, never, always}, 1000, 5},
	}
	for _, c := range cases {
		src := &sequence{values: c.draws}
		got, err := Generate(c.cfg, src)
		if err != nil || got != c.want || src.used != c.used {
			t.Fatalf("%s: got %v (draws %d) / %v, want %v (draws %d)", c.name, got, src.used, err, c.want, c.used)
		}
	}
}

func TestGenerateMidTierReplacement(t *testing.T) {
	// EndRate ≈ 200 checks tiers 50 and 100 only; the second triggers.
	span := float64(uint64(1) << randomBits)
	r := uint64(span * (1 - 0.97/200))
	src := &sequence{values: []uint64{rBits(r), never, always}}
	got, err := Generate(cfg0970(), src)
	if err != nil || got != 100 || src.used != 3 {
		t.Fatalf("got %v (draws %d) / %v", got, src.used, err)
	}
	src = &sequence{values: []uint64{rBits(r), never, never}}
	got, _ = Generate(cfg0970(), src)
	if math.Abs(got-200) > 1e-9 || src.used != 3 {
		t.Fatalf("untriggered rate changed: %v (draws %d)", got, src.used)
	}
}

func TestGenerateKeepsFullPrecision(t *testing.T) {
	r := uint64(1)<<49 + 12345
	got, _ := Generate(cfg0970(), &sequence{values: []uint64{rBits(r)}})
	span := float64(uint64(1) << randomBits)
	want := 0.97 * span / (span - float64(r))
	if got != want || got == math.Floor(got*100)/100 {
		t.Fatalf("EndRate must stay unrounded: got %v want %v", got, want)
	}
}

func TestGenerateEntropyFailurePropagates(t *testing.T) {
	sentinel := errors.New("entropy down")
	for _, failAt := range []int{0, 1} {
		src := &sequence{values: []uint64{rBits(maxR), never}, err: sentinel, failAt: failAt}
		if _, err := Generate(cfg0970(), src); !errors.Is(err, sentinel) {
			t.Fatalf("failure at draw %d hidden: %v", failAt, err)
		}
	}
}

func TestTheoryRTPFlatBelowFirstTier(t *testing.T) {
	cfg := cfg0970()
	for _, x := range []float64{1, 1.01, 1.5, 2, 10, 49.99, 50} {
		got := TheoryRTP(cfg, x)
		want := 0.97
		if x == 50 {
			want = 0.97 * (1 - cfg.TriggerProbs()[0])
		}
		if math.Abs(got-want) > 1e-12 {
			t.Fatalf("x=%v: %v want %v", x, got, want)
		}
	}
	cfg.RTP = 1.05
	if got := TheoryRTP(cfg, 1.02); math.Abs(got-1.02) > 1e-12 {
		t.Fatalf("below rtp every round survives: %v", got)
	}
	if TheoryRTP(cfg, cfg.MaxEndRate) != 0 {
		t.Fatal("cash-out at the cap must lose")
	}
}

func TestTheoryRTPTiersFollow5102Formula(t *testing.T) {
	// 5102's trigger_i = reject_i − reject_{i−1} slightly overshoots each tier's target;
	// these are the exact values of that formula, matching 5102's own simulation report.
	cfg := cfg0970()
	for _, c := range []struct{ x, want float64 }{
		{60, 0.96},
		{200, 0.930309},
		{600, 0.901537},
		{2000, 0.808595},
	} {
		if got := TheoryRTP(cfg, c.x); math.Abs(got-c.want) > 5e-6 {
			t.Fatalf("x=%v: %.6f want %.6f", c.x, got, c.want)
		}
	}
}
