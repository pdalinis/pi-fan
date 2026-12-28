package shlex
import ("testing";"reflect")
func TestSplitWithComments(t *testing.T) {
 for _, tc := range []struct{in string; want []string; fail bool}{
  {"one # hi there\ntwo",[]string{"one"," hi there","two"},false},
  {"a#b 'a b' \"#q\" #tail",[]string{"a#b","a b","#q","tail"},false},
  {"#\n'' # a\n#b",[]string{"",""," a","b"},false},
  {"ok # before\n'bad",[]string{"ok"," before"},true},
  {"ok # before\nbad\\",[]string{"ok"," before"},true},
  {"",[]string{},false},
 } {
  got,err:=SplitWithComments(tc.in)
  if (err!=nil)!=tc.fail || !reflect.DeepEqual(got,tc.want) {t.Errorf("%q => %q %v",tc.in,got,err)}
 }
 got,err:=Split("one # hi\ntwo")
 if err!=nil || !reflect.DeepEqual(got,[]string{"one","two"}) {t.Fatal(got,err)}
}
