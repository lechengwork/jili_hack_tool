package setting

import (
	"fmt"
	"math"
)

// VersionSetting contains approved bounds, not an inferred distribution.
// Math must add its own version-specific distribution parameters here as needed.
type VersionSetting struct {
	MinEndRate float64
	MaxEndRate float64
}

func (s VersionSetting) Validate() error {
	if math.IsNaN(s.MinEndRate) || math.IsInf(s.MinEndRate, 0) || s.MinEndRate < 1 {
		return fmt.Errorf("minimum crash rate must be finite and >= 1")
	}
	if math.IsNaN(s.MaxEndRate) || math.IsInf(s.MaxEndRate, 0) || s.MaxEndRate < s.MinEndRate {
		return fmt.Errorf("maximum crash rate must be finite and >= minimum")
	}
	return nil
}
