// Package randomNumber provides a per-call entropy interface and a standard-library source.
package randomNumber

import (
	"crypto/rand"
	"encoding/binary"
	"errors"
)

// Source may be replaced with a deterministic sequence in math tests.
// Implementations must report entropy failure, never fall back to a fixed/time seed.
type Source interface {
	Uint64() (uint64, error)
}

type CryptoSource struct{}

func (CryptoSource) Uint64() (uint64, error) {
	var b [8]byte
	if _, err := rand.Read(b[:]); err != nil {
		return 0, err
	}
	return binary.LittleEndian.Uint64(b[:]), nil
}

// UnitFloat64 produces 53-bit U in [0,1). U may be exactly 0, never 1.
// This is a conversion helper, NOT a crash distribution. Math must handle U=0 explicitly.
func UnitFloat64(source Source) (float64, error) {
	if source == nil {
		return 0, errors.New("nil random source")
	}
	n, err := source.Uint64()
	if err != nil {
		return 0, err
	}
	return float64(n>>11) * (1.0 / (1 << 53)), nil
}
