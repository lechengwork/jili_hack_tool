package game

import (
	"math"

	"crashmath/entity/setting"
)

// TheoryRTP 固定自動兌現倍率 x（一單位本金、嚴格 x < EndRate 才贏、含本金）的解析 RTP。
// P(EndRate > x) = min(1, RTP/x) × Π_{Multiplier_i ≤ x}(1 − trigger_i)，x ≥ 上限時為 0。
// 被壓回 Multiplier_i 的爆點等於 x 時算輸，所以連乘包含 Multiplier_i == x 這一級。
// 忽略 50-bit 亂數離散化（誤差 < 2^-50）。
func TheoryRTP(cfg setting.VersionSetting, x float64) float64 {
	if math.IsNaN(x) || x < 1 || x >= cfg.MaxEndRate {
		return 0
	}
	survive := math.Min(1, cfg.RTP/x)
	for i, trigger := range cfg.TriggerProbs() {
		if cfg.GuaranteeRTPs[i].Multiplier > x {
			break
		}
		survive *= 1 - trigger
	}
	return x * survive
}
