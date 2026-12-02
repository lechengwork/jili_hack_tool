package g4104

import (
	"errors"
	"math"
	"testing"

	"crashmath/entity/result"
	"crashmath/game"
)

func TestUnknownVersionHasNoFallback(t *testing.T) {
	for _, v := range []string{"not-installed", "0975", "0880"} {
		out, err := GetCrashResult(&result.CrashInput{Version: v})
		if out != nil || !errors.Is(err, game.ErrUnsupportedVersion) {
			t.Fatalf("%s must be rejected, got %+v / %v", v, out, err)
		}
	}
}

func TestVersionsMatchSettings(t *testing.T) {
	settings := VersionSettings()
	if len(settings) != len(Versions()) {
		t.Fatalf("Versions() and VersionSettings() disagree")
	}
	for _, v := range Versions() {
		cfg, ok := settings[v]
		if !ok {
			t.Fatalf("version %s has no setting", v)
		}
		for i, p := range cfg.TriggerProbs() {
			if p < 0 || p > 1 {
				t.Fatalf("version %s tier %d trigger prob %v out of [0,1]", v, i, p)
			}
		}
	}
}

func TestEveryVersionProducesBoundedResults(t *testing.T) {
	for _, v := range Versions() {
		cfg := VersionSettings()[v]
		for i := 0; i < 2000; i++ {
			out, err := GetCrashResult(&result.CrashInput{Version: v})
			if err != nil || out.EndRate < cfg.MinEndRate || out.EndRate > cfg.MaxEndRate || math.IsNaN(out.EndRate) {
				t.Fatalf("version %s: %+v / %v", v, out, err)
			}
		}
	}
}

// 1050 的最低爆點是 1.05，兌現倍率低於 1.05 時每局都贏，RTP 等於兌現倍率本身。
func TestBelowFirstTierEveryCashOutGetsVersionRTP(t *testing.T) {
	for _, v := range Versions() {
		cfg := VersionSettings()[v]
		for _, x := range []float64{1.01, 1.5, 2, 5, 10, 49.99} {
			want := math.Min(x, cfg.RTP)
			if got := game.TheoryRTP(cfg, x); math.Abs(got-want) > 1e-12 {
				t.Fatalf("version %s x=%v: theory RTP %v want %v", v, x, got, want)
			}
		}
	}
}
