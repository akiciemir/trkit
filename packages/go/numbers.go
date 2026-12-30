package trkit

import (
	"fmt"

	"github.com/akiciemir/trkit/packages/go/internal/number"
)

// MaxNumber is the largest absolute value Numwords reads.
const MaxNumber = number.Max

var (
	numOnes = [...]string{"sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"}
	numTens = [...]string{"", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"}
)

// Numwords returns the Turkish reading of n: Numwords(45) == "kırk beş",
// Numwords(1000) == "bin". |n| must not exceed MaxNumber.
func Numwords(n int) (string, error) {
	if n > MaxNumber || n < -MaxNumber {
		return "", fmt.Errorf("trkit: Numwords supports 0..%d, got %d", MaxNumber, n)
	}
	if n < 0 {
		return "eksi " + underBillion(-n), nil
	}
	return underBillion(n), nil
}

func underBillion(n int) string {
	m, rest := n/1_000_000, n%1_000_000
	if m == 0 {
		return underMillion(n)
	}
	return join(underMillion(m)+" milyon", underMillion(rest), rest)
}

func underMillion(n int) string {
	t, rest := n/1000, n%1000
	if t == 0 {
		return underThousand(n)
	}
	head := "bin"
	if t > 1 {
		head = underThousand(t) + " bin"
	}
	return join(head, underThousand(rest), rest)
}

func underThousand(n int) string {
	h, rest := n/100, n%100
	if h == 0 {
		return underHundred(n)
	}
	head := "yüz"
	if h > 1 {
		head = numOnes[h] + " yüz"
	}
	return join(head, underHundred(rest), rest)
}

func underHundred(n int) string {
	t, o := n/10, n%10
	switch {
	case t == 0:
		return numOnes[o]
	case o == 0:
		return numTens[t]
	}
	return numTens[t] + " " + numOnes[o]
}

func join(head, tail string, rest int) string {
	if rest == 0 {
		return head
	}
	return head + " " + tail
}
