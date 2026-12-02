package g4104

import "crashmath/entity/setting"

const MachineID = 4104
const ProviderGameID = 224

// maxEndRate 照 aviator 5102（不用整數，避免被看出有設定上限）。
const maxEndRate = 500_007.15

// Versions 本機台支援的版本，照 aviator 5102。
func Versions() []string {
	return []string{"0800", "0920", "0960", "0970", "1050"}
}

// VersionSettings 各版本設定，RTP 與 GuaranteeRTPs 數值照 aviator 5102 setting_5102.go。
// GuaranteeRTPs：兌現倍率超過該倍率時的期望 RTP，例如 0970 在 50~100 倍為 96%、1000 倍以上為 80%。
func VersionSettings() map[string]setting.VersionSetting {
	build := func(rtp float64, tiers [4]float64) setting.VersionSetting {
		return setting.VersionSetting{
			MinEndRate: 1,
			MaxEndRate: maxEndRate,
			RTP:        rtp,
			GuaranteeRTPs: []setting.GuaranteeRTP{
				{Multiplier: 50, RTP: tiers[0]},
				{Multiplier: 100, RTP: tiers[1]},
				{Multiplier: 500, RTP: tiers[2]},
				{Multiplier: 1000, RTP: tiers[3]},
			},
		}
	}
	return map[string]setting.VersionSetting{
		"0800": build(0.80, [4]float64{0.79, 0.76, 0.73, 0.63}),
		"0920": build(0.92, [4]float64{0.91, 0.88, 0.85, 0.75}),
		"0960": build(0.96, [4]float64{0.95, 0.92, 0.89, 0.79}),
		"0970": build(0.97, [4]float64{0.96, 0.93, 0.90, 0.80}),
		"1050": build(1.05, [4]float64{1.04, 1.01, 0.98, 0.88}),
	}
}
