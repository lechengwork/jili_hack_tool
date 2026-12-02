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
	ErrInvalidResult      = errors.New("invalid crash result")
)

// randomBits 與 aviator 5102 相同，爆點用 50-bit 整數亂數 r ∈ [0, 2^50)。
const randomBits = 50

// Generate 照 aviator 5102 GetOdds：EndRate = RTP·2^50 / (2^50 − r)，至少 1 倍、不超過上限，
// 再依 GuaranteeRTPs 由低到高，超過該倍率時以替換機率壓回該倍率。
// 與 5102 唯一差別是不截到小數兩位：兌現規則為嚴格小於爆點，截位會讓低倍率兌現的 RTP 偏低。
func Generate(cfg setting.VersionSetting, source randomNumber.Source) (float64, error) {
	if err := cfg.Validate(); err != nil {
		return 0, err
	}
	if source == nil {
		return 0, fmt.Errorf("%w: nil random source", ErrInvalidInput)
	}
	n, err := source.Uint64()
	if err != nil {
		return 0, err
	}
	const span = float64(uint64(1) << randomBits)
	r := float64(n >> (64 - randomBits))
	rate := cfg.RTP * span / (span - r)
	rate = math.Max(rate, 1)
	rate = math.Min(rate, cfg.MaxEndRate)

	for i, trigger := range cfg.TriggerProbs() {
		mul := cfg.GuaranteeRTPs[i].Multiplier
		if rate <= mul {
			break
		}
		u, err := randomNumber.UnitFloat64(source)
		if err != nil {
			return 0, err
		}
		if u < trigger {
			rate = mul
		}
	}
	return rate, nil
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
