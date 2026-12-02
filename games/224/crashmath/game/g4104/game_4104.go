package g4104

import (
	"crashmath/entity/result"
	"crashmath/game"
)

var crashMath, crashMathErr = game.New(VersionSettings())

// GetCrashResult is the one function the server calls once for a new room round.
// Persist a successful result before opening bets; crash/settlement retries reuse it.
// Supported versions are listed by Versions(); unknown versions return ErrUnsupportedVersion.
// EndRate stays private until FlyEnd. It is shared by every account and both bet areas.
func GetCrashResult(in *result.CrashInput) (*result.CrashOutput, error) {
	if crashMathErr != nil {
		return nil, crashMathErr
	}
	return crashMath.GetCrashResult(in)
}
