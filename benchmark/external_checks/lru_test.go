package lru

import (
	"reflect"
	"testing"
)

func TestResize(t *testing.T) {
	var c Cache
	if c.Resize(3) != 0 || c.MaxEntries != 3 {
		t.Fatal("zero value")
	}
	var evicted []int
	c.OnEvicted = func(k Key, v interface{}) {
		if v != k.(int)*10 {
			t.Fatal("value")
		}
		evicted = append(evicted, k.(int))
	}
	for i := 1; i <= 3; i++ {
		c.Add(i, i*10)
	}
	c.Get(1)
	if c.Resize(-1) != -1 || c.MaxEntries != 3 || c.Len() != 3 || len(evicted) != 0 {
		t.Fatal("negative")
	}
	if c.Resize(2) != 1 || c.MaxEntries != 2 || c.Len() != 2 {
		t.Fatal("shrink")
	}
	c.Add(4, 40)
	if !reflect.DeepEqual(evicted, []int{2, 3}) {
		t.Fatal("survivor order", evicted)
	}
	if c.Resize(0) != 0 || c.MaxEntries != 0 {
		t.Fatal("unlimited")
	}
	for i := 5; i <= 7; i++ {
		c.Add(i, i*10)
	}
	if c.Len() != 5 || c.Resize(2) != 3 || !reflect.DeepEqual(evicted, []int{2, 3, 1, 4, 5}) {
		t.Fatal("batch", evicted)
	}
	if c.Resize(2) != 0 || c.Resize(4) != 0 || c.MaxEntries != 4 || c.Len() != 2 {
		t.Fatal("grow")
	}
	c.Clear()
	if c.Resize(1) != 0 || c.MaxEntries != 1 {
		t.Fatal("cleared")
	}
	c.Add(8, 80)
	c.Add(9, 90)
	if c.Len() != 1 || evicted[len(evicted)-1] != 8 {
		t.Fatal("future limit")
	}
}
