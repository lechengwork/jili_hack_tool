package game

import (
	"errors"
	"math"
	"sync"
	"sync/atomic"
	"testing"

	"crashmath/entity/result"
	"crashmath/entity/setting"
	"crashmath/randomNumber"
)

var testVersions = map[string]setting.VersionSetting{"test-only": {MinEndRate: 1, MaxEndRate: 100}}

func TestScaffoldNeverReturnsFakeResult(t *testing.T) {
	engine, err := New(testVersions)
	if err != nil {
		t.Fatal(err)
	}
	out, err := engine.GetCrashResult(&result.CrashInput{Version: "test-only"})
	if out != nil || !errors.Is(err, ErrMathNotImplemented) {
		t.Fatalf("unfilled math must return a typed error, got %+v / %v", out, err)
	}
}

func TestRejectInvalidInputAndConfiguration(t *testing.T) {
	engine, _ := New(testVersions)
	for _, in := range []*result.CrashInput{nil, {}, {Version: " test-only"}} {
		if _, err := engine.GetCrashResult(in); !errors.Is(err, ErrInvalidInput) {
			t.Fatalf("input %+v: %v", in, err)
		}
	}
	if _, err := engine.GetCrashResult(&result.CrashInput{Version: "unknown"}); !errors.Is(err, ErrUnsupportedVersion) {
		t.Fatal(err)
	}
	for _, cfg := range []setting.VersionSetting{
		{MinEndRate: 0.99, MaxEndRate: 10},
		{MinEndRate: math.NaN(), MaxEndRate: 10},
		{MinEndRate: 1, MaxEndRate: math.Inf(1)},
		{MinEndRate: 2, MaxEndRate: 1},
	} {
		if _, err := New(map[string]setting.VersionSetting{"bad": cfg}); err == nil {
			t.Fatalf("accepted invalid settings %+v", cfg)
		}
	}
}

func TestRawPrecisionBoundsAndGeneratorFailure(t *testing.T) {
	for _, value := range []float64{1, 1.999, 2.000000000000001, 23.362868125905347, 100} {
		engine, _ := newWithDependencies(testVersions, func(setting.VersionSetting, randomNumber.Source) (float64, error) {
			return value, nil
		}, func() randomNumber.Source { return randomNumber.CryptoSource{} })
		out, err := engine.GetCrashResult(&result.CrashInput{Version: "test-only"})
		if err != nil || out.EndRate != value {
			t.Fatalf("raw precision changed: %v -> %+v / %v", value, out, err)
		}
	}
	for _, value := range []float64{0.99, 100.001, math.NaN(), math.Inf(1), math.Inf(-1)} {
		engine, _ := newWithDependencies(testVersions, func(setting.VersionSetting, randomNumber.Source) (float64, error) {
			return value, nil
		}, func() randomNumber.Source { return randomNumber.CryptoSource{} })
		if out, err := engine.GetCrashResult(&result.CrashInput{Version: "test-only"}); out != nil || !errors.Is(err, ErrInvalidResult) {
			t.Fatalf("accepted invalid output %v", value)
		}
	}
	sentinel := errors.New("entropy unavailable")
	engine, _ := newWithDependencies(testVersions, func(setting.VersionSetting, randomNumber.Source) (float64, error) {
		return 0, sentinel
	}, func() randomNumber.Source { return randomNumber.CryptoSource{} })
	if out, err := engine.GetCrashResult(&result.CrashInput{Version: "test-only"}); out != nil || !errors.Is(err, sentinel) {
		t.Fatal("generator error was hidden or replaced by a result")
	}
}

func TestImmutableSettingsAndPerCallSources(t *testing.T) {
	var sources atomic.Int64
	versions := map[string]setting.VersionSetting{"test-only": {MinEndRate: 1, MaxEndRate: 100}}
	engine, _ := newWithDependencies(versions, func(setting.VersionSetting, randomNumber.Source) (float64, error) {
		return 2.5, nil
	}, func() randomNumber.Source {
		sources.Add(1)
		return randomNumber.CryptoSource{}
	})
	versions["test-only"] = setting.VersionSetting{MinEndRate: 1, MaxEndRate: 2}
	var wg sync.WaitGroup
	for i := 0; i < 64; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			out, err := engine.GetCrashResult(&result.CrashInput{Version: "test-only"})
			if err != nil || out.EndRate != 2.5 {
				t.Errorf("unexpected result %+v / %v", out, err)
			}
		}()
	}
	wg.Wait()
	if sources.Load() != 64 {
		t.Fatal("random source must be created once per call")
	}
}
