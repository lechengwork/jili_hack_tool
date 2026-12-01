package g4104

import (
	"errors"
	"testing"

	"crashmath/entity/result"
	"crashmath/game"
)

func TestUnfilledMachineHasNoFallbackVersion(t *testing.T) {
	if len(VersionSettings()) != 0 {
		t.Skip("math team has supplied version settings; replace this scaffold assertion with version-specific tests")
	}
	out, err := GetCrashResult(&result.CrashInput{Version: "not-installed"})
	if out != nil || !errors.Is(err, game.ErrUnsupportedVersion) {
		t.Fatalf("unconfigured engine must reject: %+v / %v", out, err)
	}
}
