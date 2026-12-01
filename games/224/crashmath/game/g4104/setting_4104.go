package g4104

import "crashmath/entity/setting"

const MachineID = 4104
const ProviderGameID = 224

// VersionSettings is for the math team to fill with its approved versions and bounds.
// TODO(math): add approved entries and any distribution parameters to VersionSetting.
// No RTP versions, maximum rate, probabilities or default fallback are guessed here.
func VersionSettings() map[string]setting.VersionSetting {
	return map[string]setting.VersionSetting{}
}
