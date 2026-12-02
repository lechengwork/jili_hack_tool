package setting

import (
	"fmt"
	"math"
)

// GuaranteeRTP 兌現倍率超過 Multiplier 時的期望 RTP（比照 aviator 5102 的 TargetRtp）。
type GuaranteeRTP struct {
	Multiplier float64
	RTP        float64
}

// VersionSetting 一個版本的爆點分布設定。
// 基礎分布 P(EndRate > x) = RTP / x；GuaranteeRTPs 依倍率由低到高排列，
// 用替換機率把超過該倍率的爆點壓回該倍率，讓高倍率兌現的 RTP 降到指定值。
type VersionSetting struct {
	MinEndRate    float64
	MaxEndRate    float64
	RTP           float64
	GuaranteeRTPs []GuaranteeRTP
}

func (s VersionSetting) Validate() error {
	if math.IsNaN(s.MinEndRate) || math.IsInf(s.MinEndRate, 0) || s.MinEndRate < 1 {
		return fmt.Errorf("minimum crash rate must be finite and >= 1")
	}
	if math.IsNaN(s.MaxEndRate) || math.IsInf(s.MaxEndRate, 0) || s.MaxEndRate < s.MinEndRate {
		return fmt.Errorf("maximum crash rate must be finite and >= minimum")
	}
	if math.IsNaN(s.RTP) || math.IsInf(s.RTP, 0) || s.RTP <= 0 {
		return fmt.Errorf("rtp must be finite and > 0")
	}
	prevMul, prevRTP := s.MinEndRate, s.RTP
	for i, g := range s.GuaranteeRTPs {
		if math.IsNaN(g.Multiplier) || g.Multiplier <= prevMul || g.Multiplier >= s.MaxEndRate {
			return fmt.Errorf("guarantee %d: multiplier must increase strictly inside (min, max)", i)
		}
		if math.IsNaN(g.RTP) || g.RTP <= 0 || g.RTP > prevRTP {
			return fmt.Errorf("guarantee %d: rtp must be > 0 and not above the previous tier", i)
		}
		prevMul, prevRTP = g.Multiplier, g.RTP
	}
	return nil
}

// TriggerProbs 各級的替換機率，算法照 aviator 5102 generateOddsConfigs：
// reject_i = 1 − GuaranteeRTP_i / RTP，trigger_i = reject_i − reject_{i−1}。
func (s VersionSetting) TriggerProbs() []float64 {
	probs := make([]float64, len(s.GuaranteeRTPs))
	prevReject := 0.0
	for i, g := range s.GuaranteeRTPs {
		reject := 1 - g.RTP/s.RTP
		probs[i] = reject - prevReject
		prevReject = reject
	}
	return probs
}
