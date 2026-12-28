package pflag_test

import (
	"github.com/spf13/pflag"
	"reflect"
	"testing"
)

func TestFanMutation(t *testing.T) {
	for _, kind := range []string{"slice", "array"} {
		for _, op := range []string{"untouched", "append", "replace"} {
			for _, via := range []string{"Parse", "Set"} {
				f := pflag.NewFlagSet("demo", pflag.ContinueOnError)
				var ptr *[]string
				if kind == "slice" {
					ptr = f.StringSlice("tag", []string{"default"}, "")
				} else {
					ptr = f.StringArray("tag", []string{"default"}, "")
				}
				v := f.Lookup("tag").Value.(pflag.SliceValue)
				var want []string
				switch op {
				case "append":
					if err := v.Append("u,v"); err != nil {
						t.Fatal(err)
					}
					want = []string{"default", "u,v"}
				case "replace":
					src := []string{"p,q", "r"}
					if err := v.Replace(src); err != nil {
						t.Fatal(err)
					}
					src[0] = "corrupted"
					want = []string{"p,q", "r"}
				}
				if f.Changed("tag") {
					t.Fatal("early Changed")
				}
				snapshot := v.GetSlice()
				snapshot[0] = "overwritten"
				if (*ptr)[0] == "overwritten" {
					t.Fatal("GetSlice alias", kind)
				}
				var err error
				if via == "Parse" {
					err = f.Parse([]string{"--tag=x,y"})
				} else {
					err = f.Set("tag", "x,y")
				}
				if err != nil || !f.Changed("tag") {
					t.Fatal(err)
				}
				if kind == "slice" {
					want = append(want, "x", "y")
				} else {
					want = append(want, "x,y")
				}
				if !reflect.DeepEqual(*ptr, want) {
					t.Fatal(kind, op, via, *ptr, want)
				}
			}
		}
	}
}
