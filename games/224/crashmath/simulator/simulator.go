// Package simulator checks a fixed automatic-cashout strategy, not a live wallet.
package simulator

import (
	"errors"
	"math"

	"crashmath/entity/result"
)

type Generator func(*result.CrashInput) (*result.CrashOutput, error)

type Report struct {
	Rounds      int64
	Wins        int64
	CashOutRate float64
	RTP         float64 // Unit stake, strict CashOutRate < EndRate, before wallet rounding/fees.
}

// Run is opt-in; callers choose N and a supported version. No large simulation runs by default.
// A crash exactly at the target loses under this project's explicit v1 integration contract.
func Run(draw Generator, in result.CrashInput, rounds int64, cashOutRate float64) (Report, error) {
	if draw == nil || rounds <= 0 || math.IsNaN(cashOutRate) || math.IsInf(cashOutRate, 0) || cashOutRate < 1 {
		return Report{}, errors.New("invalid simulation inputs")
	}
	report := Report{CashOutRate: cashOutRate}
	for i := int64(0); i < rounds; i++ {
		request := in
		out, err := draw(&request)
		if err != nil {
			return Report{}, err
		}
		if out == nil || math.IsNaN(out.EndRate) || math.IsInf(out.EndRate, 0) || out.EndRate < 1 {
			return Report{}, errors.New("invalid generator output")
		}
		report.Rounds++
		if cashOutRate < out.EndRate {
			report.Wins++
		}
	}
	report.RTP = float64(report.Wins) / float64(report.Rounds) * cashOutRate
	return report, nil
}
