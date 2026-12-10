"""The store holder's ``state_meta`` prefix read: empty prefix, special chars, and index seek."""
from persistence_assembly import open_persistence, profile_scope
from tests.fixtures.storage_holder import raw_holder


def test_empty_prefix(tmp_path):
    with open_persistence(profile_scope(home=tmp_path)) as store:
        store.state_meta.set("loop:s1", "1")
        assert raw_holder(store).list_meta_prefix("") == []


def test_prefix_matches_literal_wildcards_and_uses_index_search(tmp_path):
    with open_persistence(profile_scope(home=tmp_path)) as store:
        holder = raw_holder(store)
        store.state_meta.set("loop:a", "1")
        store.state_meta.set("loop:b", "2")
        store.state_meta.set("loop;c", "3")
        store.state_meta.set("loop_x:d", "4")
        store.state_meta.set("a%b:1", "5")
        store.state_meta.set("axb:1", "6")

        assert sorted(holder.list_meta_prefix("loop:")) == [("loop:a", "1"), ("loop:b", "2")]
        assert sorted(holder.list_meta_prefix("a%b:")) == [("a%b:1", "5")]

        with holder._read_ctx() as conn:
            plan = conn.execute(
                "EXPLAIN QUERY PLAN SELECT key, value FROM state_meta WHERE key >= ? AND key < ?",
                ("loop:", "loop;"),
            ).fetchall()
        plan_text = " ".join(str(r[3]) for r in plan)
        assert "SEARCH" in plan_text and "SCAN" not in plan_text
