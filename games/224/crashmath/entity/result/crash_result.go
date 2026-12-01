// Package result defines the stable server-to-math boundary for platform 4104 / JILI 224.
package result

// CrashInput is per room round, never per player or per bet area.
// Version is an opaque configuration ID; no numeric RTP is inferred from its name.
type CrashInput struct {
	Version string `json:"version"`
}

// CrashOutput is server-private until the round crashes.
// EndRate is the unrounded crash multiplier, not a payout or the latest displayed rate.
// Do not send it in BetResp, SyncRate, logs accessible to players, or an early API response.
type CrashOutput struct {
	EndRate float64 `json:"end_rate"`
}
