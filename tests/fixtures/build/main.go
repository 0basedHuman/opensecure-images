// SPDX-License-Identifier: Apache-2.0
// This offline fixture has no network client, credential input or product role.
package main

import (
	"fmt"
	"os"
	"strings"
)

func main() {
	if len(os.Args) != 2 || os.Args[1] != "check" {
		os.Exit(64)
	}
	status, err := os.ReadFile("/proc/self/status")
	if err != nil || os.Getuid() != 65532 || os.Getgid() != 65532 {
		os.Exit(11)
	}
	for _, line := range []string{"CapEff:\t0000000000000000", "CapBnd:\t0000000000000000", "NoNewPrivs:\t1"} {
		if !strings.Contains(string(status), line+"\n") {
			os.Exit(12)
		}
	}
	if _, err = os.Stat("/var/run/docker.sock"); !os.IsNotExist(err) {
		os.Exit(13)
	}
	if err = os.WriteFile("/write-check", []byte("probe"), 0600); err == nil {
		os.Exit(14)
	}
	fmt.Println("fixture-ok")
}
