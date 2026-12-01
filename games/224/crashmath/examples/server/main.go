// This compiles as a server integration example. It does not start a server or place a bet.
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"os"

	"crashmath/entity/result"
	"crashmath/game/g4104"
)

func main() {
	version := flag.String("version", "", "approved math version (must be supplied)")
	flag.Parse()
	// Server: call once, persist result under its round ID, then open the betting window.
	// This console is a development example only; never return its JSON to a player pre-crash.
	out, err := g4104.GetCrashResult(&result.CrashInput{Version: *version})
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
