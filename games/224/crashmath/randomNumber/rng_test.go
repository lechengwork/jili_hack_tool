package randomNumber

import (
	"errors"
	"math"
	"testing"
)

type fixed struct {
	n   uint64
	err error
}

func (f fixed) Uint64() (uint64, error) { return f.n, f.err }

func TestUnitFloatEndpointsAndErrors(t *testing.T) {
	for _, n := range []uint64{0, 1, 1 << 63, math.MaxUint64} {
		got, err := UnitFloat64(fixed{n: n})
		if err != nil || got < 0 || got >= 1 {
			t.Fatalf("unexpected U %v / %v", got, err)
		}
	}
	zero, _ := UnitFloat64(fixed{})
	if zero != 0 {
		t.Fatal("zero must not be silently resampled or changed")
	}
	errSource := errors.New("test source failed")
	if _, err := UnitFloat64(fixed{err: errSource}); !errors.Is(err, errSource) {
		t.Fatal("random source failure was hidden")
	}
	if _, err := UnitFloat64(nil); err == nil {
		t.Fatal("nil source accepted")
	}
}
