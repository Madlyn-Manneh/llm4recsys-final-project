"""Validate the nine frozen rankings and write aggregate defence evidence."""

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

METHODS = (
    "raw_history", "structured_history", "qwen_summary", "template_summary",
    "fact_preserving_summary", "course_ranker", "course_ranker_shuffled",
    "d_profile", "e_shuffled_profile",
)
COMPARISONS = (
    ("qwen_summary", "raw_history"), ("template_summary", "raw_history"),
    ("fact_preserving_summary", "structured_history"), ("d_profile", "qwen_summary"),
    ("e_shuffled_profile", "d_profile"), ("course_ranker_shuffled", "course_ranker"),
)


def read_rows(archive, member):
    return [json.loads(row) for row in archive.read(member).splitlines()]


def paired(first, second):
    deltas = [left - right for left, right in zip(first, second, strict=True)]
    wins = sum(delta > 1e-12 for delta in deltas)
    losses = sum(delta < -1e-12 for delta in deltas)
    return {"mean_delta": sum(deltas) / len(deltas), "better": wins,
            "same": len(deltas) - wins - losses, "worse": losses}


def evaluate(package, data, rankings, provenance):
    with TemporaryDirectory(prefix="defence433-") as loc, ZipFile(package) as course, ZipFile(rankings) as run:
        output = Path(loc)
        prefix = "FAR_Trans_GSB_FKN_Final_433_v2/"
        for member in ("protocol.json", "users.txt", "fkn_final_evaluate.py",
                       "far_trans_starter/starter.py", "reference_metrics/result.json"):
            destination = output / member
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(course.read(prefix + member))
        sys.path.insert(0, str(output))
        import fkn_final_evaluate as official
        from far_trans_starter import starter

        protocol = json.loads((output / "protocol.json").read_bytes())
        reference = json.loads((output / "reference_metrics/result.json").read_bytes())
        prepared = json.loads(run.read("prepared.json"))
        model = json.loads(run.read("model.json"))
        timings = json.loads(run.read("stage_timings.json"))
        assets, profiles, history, truth, end, _ = starter.load_data(
            data, protocol["cutoff"], protocol["horizon_days"],
        )
        official_users = (output / "users.txt").read_bytes()
        assert len(assets) == protocol["eligible_assets"] and end == protocol["end_exclusive"]
        assert sha256(official_users).hexdigest() == protocol["users_sha256"]
        assert official_users == run.read("users.txt")
        users = starter.select_users(profiles, history, protocol["cohort"], None, output / "users.txt")
        assert len(users) == len(set(users)) == 433
        assert all(len(truth.get(uid, ())) >= 3 for uid in users)
        orders = read_rows(run, "candidate_order.jsonl")
        assert [row["user_id"] for row in orders] == users
        candidates = [row["candidate_ids"] for row in orders]
        assert all(len(pool) == len(set(pool)) == 50 and set(pool) <= assets.keys() for pool in candidates)
        order_hash = sha256("\n".join(",".join(pool) for pool in candidates).encode()).hexdigest()
        assert order_hash == prepared["candidate_order_sha256"] == provenance["candidate_order_sha256"]
        starter_protocol = json.loads(run.read("starter_protocol.json"))
        assert starter_protocol["users"] == users
        assert starter_protocol["protocol_hash"] == prepared["starter_protocol_hash"]

        cbf = [pool[:10] for pool in candidates]
        cbf_scores = [starter.ndcg10(ranking, truth[uid]) for uid, ranking in zip(users, cbf, strict=True)]
        cbf_mean = sum(cbf_scores) / len(users)
        # The matched comparator is the exact order from this run. The supplied
        # aggregate can differ if the Python build resolves floating ties differently.
        primary = {"cbf_unchanged": {"users": len(users), "ndcg_at_10": cbf_mean}}
        orderings, user_values, fallback_flags = {"cbf_unchanged": cbf}, {"cbf_unchanged": cbf_scores}, {}
        csv_hashes = {}
        for method in METHODS:
            filename = method + "_rankings.jsonl"
            assert sha256(run.read(filename)).hexdigest() == provenance["rankings_sha256"][method]
            rows = read_rows(run, filename)
            assert [row["user_id"] for row in rows] == users
            ranking_list = []
            submission = output / (method + ".csv")
            with submission.open("x", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["method", "user_id", "rank", "ISIN"])
                for uid, row, pool in zip(users, rows, candidates, strict=True):
                    ranking = starter.validate_ranking(row["ranked_ids"], pool)
                    assert row["stage"] == "ranker" and row["protocol_hash"] == prepared["starter_protocol_hash"]
                    assert not row["fallback"] or ranking == pool[:10]
                    ranking_list.append(ranking)
                    writer.writerows((method, uid, i, isin) for i, isin in enumerate(ranking, 1))
            check = subprocess.run(
                [sys.executable, str(output / "fkn_final_evaluate.py"), "--data-dir", str(data),
                 "--predictions", str(submission)],
                check=True, capture_output=True, text=True,
            )
            checked = json.loads(check.stdout)
            assert checked["method"] == method and checked["metrics"]["users"] == len(users)
            scores = [starter.ndcg10(ranking, truth[uid]) for uid, ranking in zip(users, ranking_list, strict=True)]
            assert math.isclose(sum(scores) / len(users), checked["metrics"]["ndcg_at_10"], rel_tol=0, abs_tol=1e-14)
            csv_hashes[method] = checked["predictions_sha256"]
            primary[method] = dict(
                checked["metrics"], fallbacks=sum(row["fallback"] for row in rows),
                repairs=sum(row["parse_repaired"] for row in rows),
                context_limit_errors=sum(row["context_limit_error"] for row in rows),
                exact_cbf_order=sum(r == initial for r, initial in zip(ranking_list, cbf, strict=True)),
            )
            user_values[method] = scores
            orderings[method] = ranking_list
            fallback_flags[method] = [row["fallback"] for row in rows]
            print(f'{method:28} {checked["metrics"]["ndcg_at_10"]:.6f}', flush=True)

        def comparison(left, right):
            return dict(
                paired(user_values[left], user_values[right]),
                identical_ordered_top10=sum(a == b for a, b in zip(orderings[left], orderings[right], strict=True)),
            )

        reach = [set(pool) & truth[uid] for uid, pool in zip(users, candidates, strict=True)]
        oracle = [starter.ndcg10(sorted(hits)[:10], truth[uid]) for uid, hits in zip(users, reach, strict=True)]
        novel = [truth[uid] - history[uid].keys() for uid in users]
        original, shuffled = "course_ranker", "course_ranker_shuffled"
        valid_both = [i for i in range(len(users)) if not fallback_flags[original][i] and not fallback_flags[shuffled][i]]
        shuffle_keys = {isin: sha256(f"0:{isin}".encode()).hexdigest() for isin in assets}
        return {
            "protocol": prepared, "inference_receipt": provenance, "model": model, "stage_timings": timings,
            "metrics": primary,
            "course_reference_metrics": reference["metrics"],
            "comparisons": {f"{left}_minus_{right}": comparison(left, right) for left, right in COMPARISONS},
            "versus_unchanged_cbf": {method: comparison(method, "cbf_unchanged") for method in METHODS},
            "coverage": {
                "users_with_reachable_target": sum(map(bool, reach)),
                "users_without_reachable_target": len(users) - sum(map(bool, reach)),
                "distinct_reachable_user_asset_targets": sum(map(len, reach)),
                "distinct_eligible_user_asset_targets": sum(len(truth[uid]) for uid in users),
                "users_with_novel_purchases": sum(map(bool, novel)),
                "users_with_only_novel_purchases": sum(new == truth[uid] for uid, new in zip(users, novel, strict=True)),
                "users_with_reachable_novel_purchases": sum(bool(new & hits) for new, hits in zip(novel, reach, strict=True)),
                "oracle_ndcg_at_10": sum(oracle) / len(users),
            },
            "candidate_position_control": {
                "valid_in_both": len(valid_both),
                "original_presented_first_ranked_first": sum(orderings[original][i][0] == candidates[i][0] for i in valid_both),
                "shuffled_presented_first_ranked_first": sum(
                    orderings[shuffled][i][0] == min(candidates[i], key=lambda isin: (shuffle_keys[isin], isin))
                    for i in valid_both
                ),
            },
            "official_evaluator_checked": list(METHODS),
            "evaluated_csv_sha256": csv_hashes,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--rankings", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.package.resolve(), args.data_dir.resolve(), args.rankings.resolve(),
                      json.loads(args.receipt.read_bytes()))
    report["profile_accounting"] = json.loads(args.profiles.read_bytes())
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
