package game

import (
	"errors"
	"fmt"
	"math"
	"strings"

	"crashmath/entity/result"
	"crashmath/entity/setting"
	"crashmath/randomNumber"
)

var (
	ErrInvalidInput       = errors.New("invalid crash input")
	ErrUnsupportedVersion = errors.New("unsupported crash version")
	ErrMathNotImplemented = errors.New("crash distribution is not implemented by math team")
	ErrInvalidResult      = errors.New("invalid crash result")
)

// Generate is the math team's implementation point.
// TODO(math): implement the approved distribution using cfg and source.
// No uniform/fixed/fitted result is supplied; missing math must fail closed.
func Generate(cfg setting.VersionSetting, source randomNumber.Source) (float64, error) {
	if err := cfg.Validate(); err != nil {
		return 0, err
	}
	if source == nil {
		return 0, fmt.Errorf("%w: nil random source", ErrInvalidInput)
	}
	return 0, ErrMathNotImplemented
}

type generator func(setting.VersionSetting, randomNumber.Source) (float64, error)

type CrashMath struct {
	versions  map[string]setting.VersionSetting
	generate  generator
	newSource func() randomNumber.Source
}

// New copies settings. Empty settings deliberately leave every version unsupported.
// Every result call receives a new random source; this wrapper has no mutable round state.
func New(versions map[string]setting.VersionSetting) (*CrashMath, error) {
	return newWithDependencies(versions, Generate, func() randomNumber.Source {
		return randomNumber.CryptoSource{}
	})
}

func newWithDependencies(versions map[string]setting.VersionSetting, draw generator, source func() randomNumber.Source) (*CrashMath, error) {
	if draw == nil || source == nil {
		return nil, fmt.Errorf("%w: missing generator or source factory", ErrInvalidInput)
	}
	copied := make(map[string]setting.VersionSetting, len(versions))
	for version, cfg := range versions {
		if version == "" || strings.TrimSpace(version) != version {
			return nil, fmt.Errorf("%w: invalid version ID", ErrInvalidInput)
		}
		if err := cfg.Validate(); err != nil {
			return nil, fmt.Errorf("version %q: %w", version, err)
		}
		copied[version] = cfg
	}
	return &CrashMath{versions: copied, generate: draw, newSource: source}, nil
}

func (m *CrashMath) GetCrashResult(in *result.CrashInput) (*result.CrashOutput, error) {
	if in == nil || in.Version == "" || strings.TrimSpace(in.Version) != in.Version {
		return nil, fmt.Errorf("%w: missing/invalid version", ErrInvalidInput)
	}
	cfg, ok := m.versions[in.Version]
	if !ok {
		return nil, fmt.Errorf("%w: %s", ErrUnsupportedVersion, in.Version)
	}
	rate, err := m.generate(cfg, m.newSource())
	if err != nil {
		return nil, fmt.Errorf("generate version %s: %w", in.Version, err)
	}
	if math.IsNaN(rate) || math.IsInf(rate, 0) || rate < cfg.MinEndRate || rate > cfg.MaxEndRate {
		return nil, fmt.Errorf("%w: outside approved finite bounds", ErrInvalidResult)
	}
	return &result.CrashOutput{EndRate: rate}, nil
}
