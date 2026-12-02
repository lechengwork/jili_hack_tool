package g4104

import (
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"testing"

	"crashmath/entity/result"
	"crashmath/game"
)

// CRASH_SIM=1 go test ./game/g4104/ -run "^Test_RTPConvergence$" -v -timeout 48h
// CRASH_SIM_ROUNDS 可改局數（預設 1 億）。每個版本輸出 4104_version<ver>.txt。
func Test_RTPConvergence(t *testing.T) {
	if os.Getenv("CRASH_SIM") != "1" {
		t.Skip("set CRASH_SIM=1 to run the RTP simulation")
	}
	rounds := int64(100_000_000)
	if s := os.Getenv("CRASH_SIM_ROUNDS"); s != "" {
		n, err := strconv.ParseInt(s, 10, 64)
		if err != nil || n <= 0 {
			t.Fatalf("bad CRASH_SIM_ROUNDS %q", s)
		}
		rounds = n
	}
	targets := cashOutTargets()
	for _, v := range Versions() {
		wins := simulate(t, v, rounds, targets)
		writeReport(t, v, rounds, targets, wins)
	}
}

// cashOutTargets 與 5102 報表相同：1.01~1.10，之後每 1.00 一格到 1007.00。
func cashOutTargets() []float64 {
	var out []float64
	for i := 101; i < 100800; i++ {
		if i <= 110 || i%100 == 0 {
			out = append(out, float64(i)/100)
		}
	}
	return out
}

// simulate 回傳每個兌現倍率的贏局數；嚴格 target < EndRate 才算贏。
func simulate(t *testing.T, version string, rounds int64, targets []float64) []int64 {
	workers := runtime.NumCPU()
	per := rounds / int64(workers)
	results := make([][]int64, workers)
	var wg sync.WaitGroup
	var errOnce sync.Once
	var firstErr error
	for w := 0; w < workers; w++ {
		n := per
		if w == workers-1 {
			n = rounds - per*int64(workers-1)
		}
		wg.Add(1)
		go func(w int, n int64) {
			defer wg.Done()
			wins := make([]int64, len(targets))
			in := &result.CrashInput{Version: version}
			for i := int64(0); i < n; i++ {
				out, err := GetCrashResult(in)
				if err != nil {
					errOnce.Do(func() { firstErr = err })
					return
				}
				for j, x := range targets {
					if x >= out.EndRate {
						break
					}
					wins[j]++
				}
			}
			results[w] = wins
		}(w, n)
	}
	wg.Wait()
	if firstErr != nil {
		t.Fatal(firstErr)
	}
	total := make([]int64, len(targets))
	for _, wins := range results {
		for j, c := range wins {
			total[j] += c
		}
	}
	return total
}

func writeReport(t *testing.T, version string, rounds int64, targets []float64, wins []int64) {
	cfg := VersionSettings()[version]
	var b strings.Builder
	fmt.Fprintf(&b, "machineId\t%d\nversion\t%s\ntotalRound\t%d\nrule\tcashOutMul < EndRate\n\n", MachineID, version, rounds)
	b.WriteString("cashOutMul\ttheoryRTP\tsimRTP\n")
	for j, x := range targets {
		sim := float64(wins[j]) / float64(rounds) * x
		fmt.Fprintf(&b, "%.2f\t%.4f\t%.4f\n", x, game.TheoryRTP(cfg, x), sim)
	}
	path := filepath.Join(".", fmt.Sprintf("%d_version%s.txt", MachineID, version))
	if err := os.WriteFile(path, []byte(b.String()), 0o644); err != nil {
		t.Fatal(err)
	}
	t.Logf("wrote %s", path)
}
