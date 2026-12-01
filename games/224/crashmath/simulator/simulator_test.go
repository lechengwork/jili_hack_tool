package simulator

import (
	"errors"
	"testing"

	"crashmath/entity/result"
)

func TestStrictCrashBoundaryWithDeterministicSequence(t *testing.T) {
	// Project v1 rule: only 2.001 beats a 2.00 target. Equality and 1.999 lose.
	sequence := []float64{1, 1.999, 2, 2.001}
	i := 0
	report, err := Run(func(*result.CrashInput) (*result.CrashOutput, error) {
		rate := sequence[i]
		i++
		return &result.CrashOutput{EndRate: rate}, nil
	}, result.CrashInput{Version: "test-only"}, 4, 2)
	if err != nil || report.Wins != 1 || report.RTP != 0.5 {
		t.Fatalf("strict boundary contract failed: %+v / %v", report, err)
	}
}

func TestGeneratorFailureHasNoPartialSuccessReport(t *testing.T) {
	sentinel := errors.New("unfilled generator")
	report, err := Run(func(*result.CrashInput) (*result.CrashOutput, error) {
		return nil, sentinel
	}, result.CrashInput{Version: "test-only"}, 10, 2)
	if !errors.Is(err, sentinel) || report.Rounds != 0 {
		t.Fatalf("unexpected partial success %+v / %v", report, err)
	}
}
