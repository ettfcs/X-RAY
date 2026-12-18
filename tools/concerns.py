#!/usr/bin/env python3
"""Cross-cutting concern rules. Canonical definitions: common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md
(financial) and common/12_AUDIT_AREAS.md (the audit areas every X-Ray sweeps).

Schema validation already constrains vocabularies; these are the semantic rules
JSON Schema cannot express (cross-record references, alert-only versus hard
caps, evidence for verified controls and production-readiness requirements).
"""

from __future__ import annotations

FINANCIAL = "FINANCIAL_SAFETY_AND_RESOURCE_ABUSE"
CONCERN_SCOPE = "CONCERN:" + FINANCIAL
HARD_ENFORCEMENT = {"HARD_BLOCK", "THROTTLE", "DEGRADE"}
ALERT_KINDS = {"BILLING_ALERT", "ANOMALY_DETECTION", "COST_ATTRIBUTION"}
PROVIDER_KINDS = {"PROVIDER_SPEND_CAP", "BILLING_ALERT", "ANOMALY_DETECTION"}
RESOLVED = {"VERIFIED_RESOLVED"}
# The areas every X-Ray sweeps (common/12_AUDIT_AREAS.md), in report order. Each is a
# `concerns` value on findings and has one `CONCERN:<AREA>` coverage record, so an
# area that was looked at and found clean is distinguishable from one nobody opened.
AUDIT_AREAS = (
    FINANCIAL,
    "COST_EFFICIENCY",
    "SECURITY",
    "API_SURFACE",
    "PERFORMANCE",
    "CODE_QUALITY",
    "DEAD_CODE",
    "GHOST_REFERENCE",
    "DOCUMENTATION",
    "AGENT_DIRECTIVES",
    "REFERENCE_MATERIAL",
    "DEVOPS",
)
AREA_TITLES = {
    FINANCIAL: "usage cost and abuse",
    "COST_EFFICIENCY": "server and other fixed costs",
    "SECURITY": "security",
    "API_SURFACE": "endpoints and other entry points",
    "PERFORMANCE": "optimisation",
    "CODE_QUALITY": "code quality and tests",
    "DEAD_CODE": "dead code",
    "GHOST_REFERENCE": "ghost references",
    "DOCUMENTATION": "documentation",
    "AGENT_DIRECTIVES": "agent instruction files",
    "REFERENCE_MATERIAL": "reference files",
    "DEVOPS": "build, deploy and operations",
}
# The stage after which every area should have its coverage record, per profile.
SWEEP_DONE_STAGE = {"QUICK": "01", "LITE": "01", "FULL": "03"}
# Areas the session derives from the project itself (common/12_AUDIT_AREAS.md §5):
# one coverage record says what kind of project this is, one more per derived area.
PROJECT_PROFILE_SCOPE = "PROJECT_PROFILE"
PROJECT_AREA_PREFIX = "PROJECT:"
# Monthly amounts on the audited project's own bill (common/10 §2). The label is
# what the owner reads next to every amount, so an estimate never looks like a fact.
SCENARIOS = ("AS_CONFIGURED", "AT_CONFIGURED_MAXIMUM", "AT_STATED_LOAD")
SCENARIO_TITLES = {
    "AS_CONFIGURED": "as configured",
    "AT_CONFIGURED_MAXIMUM": "at the configured maximum",
    "AT_STATED_LOAD": "at the stated load",
}
BASIS_LABELS = {
    "PRICE_EVIDENCE": "price read from a recorded source",
    "RECALLED_UNVERIFIED": "ESTIMATE, price recalled and not verified",
}


def _controls(ledger: dict) -> dict[str, dict]:
    return {
        n["id"]: n
        for n in ledger.get("nodes", [])
        if isinstance(n, dict) and n.get("control")
    }


def financial_issues(ledger: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    nodes = {n.get("id"): n for n in ledger.get("nodes", []) if isinstance(n, dict)}
    flows = {f.get("id") for f in ledger.get("flows", []) if isinstance(f, dict)}
    evidence = {e.get("id") for e in ledger.get("evidence", []) if isinstance(e, dict)}
    findings = {f.get("id") for f in ledger.get("findings", []) if isinstance(f, dict)}
    work_packages = {
        w.get("id") for w in ledger.get("work_packages", []) if isinstance(w, dict)
    }
    requirements = {
        r.get("id")
        for r in ledger.get("requirements", []) + ledger.get("decisions", [])
        if isinstance(r, dict)
    }
    controls = _controls(ledger)

    for node in controls.values():
        c, nid = node["control"], node.get("id")
        if (
            c["kind"] == "PROVIDER_SPEND_CAP"
            and c["enforcement"] not in HARD_ENFORCEMENT
        ):
            errors.append(
                f"{nid}: PROVIDER_SPEND_CAP with enforcement {c['enforcement']} is not a cap; "
                "record it as BILLING_ALERT/ANOMALY_DETECTION"
            )
        if c["kind"] in ALERT_KINDS and c["enforcement"] in HARD_ENFORCEMENT:
            errors.append(
                f"{nid}: {c['kind']} cannot claim enforcement {c['enforcement']}; alerts do not stop spend"
            )
        if c["status"] in ("VERIFIED", "PARTIALLY_VERIFIED"):
            if not node.get("evidence_ids"):
                errors.append(
                    f"{nid}: control status {c['status']} requires evidence_ids"
                )
            if not c.get("verified_at"):
                errors.append(
                    f"{nid}: control status {c['status']} requires verified_at"
                )
            if c["kind"] in PROVIDER_KINDS and not c.get("verification_source"):
                errors.append(
                    f"{nid}: provider control needs verification_source (current authoritative provider "
                    "documentation or console export)"
                )
        if c["kind"] in PROVIDER_KINDS and not c.get("provider"):
            errors.append(f"{nid}: provider control must name its provider")
        for ref in c.get("required_by", []):
            if ref not in requirements:
                errors.append(f"{nid}: control.required_by target missing: {ref}")

    for rel in ledger.get("relationships", []):
        if (
            rel.get("relation_type") == "GUARDS"
            and rel.get("source_id") not in controls
        ):
            errors.append(f"{rel.get('id')}: GUARDS source must be a control node")

    for f in ledger.get("findings", []):
        fid = f.get("id")
        tagged = FINANCIAL in (f.get("concerns") or [])
        fin = f.get("financial")
        if tagged and not fin:
            errors.append(
                f"{fid}: {FINANCIAL} finding requires a 'financial' risk record"
            )
            continue
        if fin and not tagged:
            errors.append(
                f"{fid}: 'financial' record present but concerns lacks {FINANCIAL}"
            )
        if not fin:
            continue
        for field, index, label in (
            ("entry_point_ids", nodes, "node"),
            ("execution_flow_ids", flows, "flow"),
            ("existing_control_ids", controls, "control node"),
            ("bypassable_control_ids", controls, "control node"),
        ):
            for ref in fin.get(field, []):
                if ref not in index:
                    errors.append(
                        f"{fid}: financial.{field} target is not a known {label}: {ref}"
                    )
        for ref in fin.get("dependency_ids", []):
            if ref not in findings | work_packages | requirements:
                errors.append(f"{fid}: financial.dependency_ids target missing: {ref}")
        exposure = fin["exposure"]
        if exposure["assessment"] == "QUANTITATIVE":
            missing = [k for k in ("unit", "period", "currency") if not exposure.get(k)]
            if missing:
                errors.append(
                    f"{fid}: quantitative exposure needs {', '.join(missing)}"
                )
            if not exposure.get("assumptions"):
                errors.append(
                    f"{fid}: quantitative exposure needs explicit assumptions"
                )
            if not exposure.get("pricing_evidence_ids"):
                errors.append(
                    f"{fid}: quantitative exposure needs pricing_evidence_ids (never invent prices)"
                )
            if (
                exposure.get("low") is not None
                and exposure.get("high") is not None
                and exposure["low"] > exposure["high"]
            ):
                errors.append(f"{fid}: exposure low > high")
        for ref in exposure.get("pricing_evidence_ids", []):
            if ref not in evidence:
                errors.append(f"{fid}: pricing evidence missing: {ref}")
        if f.get("severity") in ("P0", "P1") and f.get("status") != "HYPOTHESIS":
            if not fin.get("acceptance_criteria"):
                errors.append(
                    f"{fid}: P0/P1 financial finding needs acceptance_criteria"
                )
            if not fin.get("validation_method"):
                warnings.append(f"FINANCIAL: {fid} has no validation_method")
        if f.get("status") in RESOLVED:
            weak = [
                c
                for c in fin.get("existing_control_ids", [])
                if c in controls and controls[c]["control"]["status"] != "VERIFIED"
            ]
            if weak:
                errors.append(
                    f"{fid}: VERIFIED_RESOLVED relies on unverified controls: {', '.join(weak)}"
                )
            if fin["exposure"]["bound"] == "UNBOUNDED":
                errors.append(
                    f"{fid}: VERIFIED_RESOLVED but exposure still marked UNBOUNDED"
                )
    errors += cost_amount_issues(ledger)
    return errors, warnings


def _amount_errors(label: str, amount: dict, evidence: set) -> list[str]:
    """Rules every monthly amount obeys, wherever it is recorded."""
    errors = []
    low, high = amount.get("monthly_low"), amount.get("monthly_high")
    if low is not None and high is not None and low > high:
        errors.append(f"{label}: monthly_low > monthly_high")
    refs = amount.get("pricing_evidence_ids") or []
    for ref in refs:
        if ref not in evidence:
            errors.append(f"{label}: pricing evidence missing: {ref}")
    if amount.get("price_basis") == "PRICE_EVIDENCE" and not refs:
        errors.append(
            f"{label}: price_basis PRICE_EVIDENCE needs pricing_evidence_ids; a price nobody read "
            "in this audit is RECALLED_UNVERIFIED (never invent prices)"
        )
    if amount.get("price_basis") == "RECALLED_UNVERIFIED" and not amount.get("confirm_with"):
        errors.append(
            f"{label}: a recalled price needs confirm_with (where the owner checks the real number)"
        )
    return errors


def cost_amount_issues(ledger: dict) -> list[str]:
    """Keep every recorded amount honest about where its price comes from.

    An amount is allowed without a price source, but then it must say so
    (``RECALLED_UNVERIFIED``) and tell the owner where to confirm it; it can
    never be recorded as evidence-backed without the evidence.
    """
    errors: list[str] = []
    evidence = {e.get("id") for e in ledger.get("evidence", []) if isinstance(e, dict)}
    for node in ledger.get("nodes", []):
        if not isinstance(node, dict):
            continue
        profile, nid = node.get("cost_profile") or {}, node.get("id")
        estimates = profile.get("estimates") or []
        if estimates and not profile.get("cost_bearing"):
            errors.append(f"{nid}: cost_profile.estimates on a component that is not cost_bearing")
        seen = set()
        for est in estimates:
            scenario = est.get("scenario")
            label = f"{nid}: cost estimate {scenario or '(no scenario)'}"
            if not scenario:
                errors.append(f"{nid}: a cost estimate on a component needs scenario ({', '.join(SCENARIOS)})")
            key = (scenario, est.get("currency"))
            if scenario and key in seen:
                errors.append(f"{label}: second estimate for the same scenario and currency (totals would count it twice)")
            seen.add(key)
            errors += _amount_errors(label, est, evidence)
        budget = profile.get("budget")
        if budget:
            refs = budget.get("evidence_ids") or []
            if not refs:
                errors.append(f"{nid}: a budget needs evidence_ids (who stated it and where); never infer a budget")
            for ref in refs:
                if ref not in evidence:
                    errors.append(f"{nid}: budget evidence missing: {ref}")
    for f in ledger.get("findings", []):
        if not isinstance(f, dict):
            continue
        fid = f.get("id")
        impact = f.get("cost_impact")
        if impact:
            if not impact.get("effect"):
                errors.append(f"{fid}: cost_impact needs effect (SAVED_IF_FIXED or AT_RISK_WHILE_OPEN)")
            errors += _amount_errors(f"{fid}: cost_impact", impact, evidence)
        exposure = (f.get("financial") or {}).get("exposure") or {}
        if exposure.get("assessment") == "ESTIMATE":
            missing = [
                k
                for k in ("period", "currency", "low", "high", "assumptions", "confirm_with")
                if exposure.get(k) in (None, "", [])
            ]
            if missing:
                errors.append(f"{fid}: estimated exposure needs {', '.join(missing)}")
            if (
                exposure.get("low") is not None
                and exposure.get("high") is not None
                and exposure["low"] > exposure["high"]
            ):
                errors.append(f"{fid}: exposure low > high")
    return errors


def concern_assessment(ledger: dict) -> dict | None:
    items = [
        c for c in ledger.get("coverage", []) if c.get("scope_id") == CONCERN_SCOPE
    ]
    return items[-1] if items else None


def area_assessment(ledger: dict, area: str) -> dict | None:
    """Latest `CONCERN:<area>` coverage record, or None when the area was never assessed."""
    scope = "CONCERN:" + area
    items = [c for c in ledger.get("coverage", []) if c.get("scope_id") == scope]
    return items[-1] if items else None


def area_warnings(state: dict, ledger: dict, profile: str | None) -> list[str]:
    """Name the audit areas nobody assessed once the audit stages are complete.

    A warning, never an error: an owner may decide an area does not matter, and
    projects recorded before the sweep existed must keep validating. The
    financial area keeps its own, earlier warning (``resume_warnings``).
    """
    stage = SWEEP_DONE_STAGE.get(profile or "FULL", "03")
    if (state.get("stages") or {}).get(stage, {}).get("status") != "COMPLETE":
        return []
    warnings = []
    missing = [
        a for a in AUDIT_AREAS if a != FINANCIAL and area_assessment(ledger, a) is None
    ]
    if missing:
        warnings.append(
            f"AUDIT AREAS NOT ASSESSED ({len(missing)} of {len(AUDIT_AREAS)}): {', '.join(missing)} "
            "have no coverage record (scope_id CONCERN:<AREA>); see common/12_AUDIT_AREAS.md"
        )
    return warnings + project_area_warnings(ledger) + cost_amount_warnings(ledger)


def project_profile(ledger: dict) -> dict | None:
    """Latest record of what kind of project this is, or None when nobody wrote one."""
    items = [c for c in ledger.get("coverage", []) if c.get("scope_id") == PROJECT_PROFILE_SCOPE]
    return items[-1] if items else None


def project_areas(ledger: dict) -> dict[str, dict]:
    """Latest coverage record of every area derived from the project, by name."""
    areas: dict[str, dict] = {}
    for c in ledger.get("coverage", []):
        scope = str(c.get("scope_id", ""))
        if scope.startswith(PROJECT_AREA_PREFIX) and scope[len(PROJECT_AREA_PREFIX):]:
            areas[scope[len(PROJECT_AREA_PREFIX):]] = c
    return areas


def project_area_warnings(ledger: dict) -> list[str]:
    """Say so when the audit asked only the questions every project gets."""
    warnings = []
    areas = project_areas(ledger)
    if project_profile(ledger) is None and not areas:
        warnings.append(
            "PROJECT AREAS NOT DERIVED: no record says what kind of project this is (scope_id "
            f"{PROJECT_PROFILE_SCOPE}) or what a specialist in it would check (scope_id "
            f"{PROJECT_AREA_PREFIX}<NAME>), so the audit asked only the questions every project gets; "
            "see common/12_AUDIT_AREAS.md §5"
        )
    elif project_profile(ledger) is None:
        # A profile with no derived area is a valid record; areas without the profile are not.
        warnings.append(
            f"PROJECT PROFILE MISSING: {len(areas)} area(s) derived from the project are recorded "
            f"({', '.join(sorted(areas)[:8])}) but no record says what kind of project this is "
            f"(scope_id {PROJECT_PROFILE_SCOPE}); see common/12_AUDIT_AREAS.md §5"
        )
    named = sorted(
        {
            name
            for f in ledger.get("findings", [])
            if isinstance(f, dict)
            for name in f.get("project_areas") or []
            if name not in areas
        }
    )
    if named:
        warnings.append(
            f"PROJECT AREAS WITHOUT A RECORD: findings name {', '.join(named)} but no coverage record "
            f"(scope_id {PROJECT_AREA_PREFIX}<NAME>) says what was examined there"
        )
    return warnings


CURRENT_VIEWS = ("AS_IS", "AS_OBSERVED", "AS_BUILT")  # what exists, oldest look first; TO_BE is a plan


def _component(node: dict):
    """What a node record is a view of: its ``entity_id``, or itself when it has none."""
    return node.get("entity_id") or node.get("id")


def _cost_views(ledger: dict) -> tuple[list[dict], list[dict], list[dict]]:
    """One record per component for anything about money.

    Returns (as it exists now, planned only, exists but only its plan says anything about cost).

    Several records may describe one component (same ``entity_id``, different ``reality``;
    common/08_DATA_DICTIONARY.md §22). Counting each would put one bill on the page two or
    three times, so the newest view of what exists that says anything about cost stands for
    the component, and a plan (``TO_BE``) never stands beside it. A plan whose component has
    no record of existing is returned apart; so is a plan whose component does exist while
    no record of what exists carries a cost profile, because that one is not "planned only".
    """
    current: dict = {}
    planned: dict = {}
    exists = set()
    for n in ledger.get("nodes", []):
        if not isinstance(n, dict):
            continue
        key = _component(n)
        reality = n.get("reality", "AS_IS")
        if reality in CURRENT_VIEWS:
            exists.add(key)
        if not n.get("cost_profile"):
            continue
        if reality not in CURRENT_VIEWS:
            planned[key] = n
            continue
        held = current.get(key)
        if held is None or CURRENT_VIEWS.index(reality) >= CURRENT_VIEWS.index(held.get("reality", "AS_IS")):
            current[key] = n
    plans = [(key, n) for key, n in planned.items() if key not in current]
    return (
        list(current.values()),
        [n for key, n in plans if key not in exists],
        [n for key, n in plans if key in exists],
    )


def _stated_budgets(ledger: dict) -> list[dict]:
    """One stated budget per component, reported on the view that stands for it on the bill.

    A budget is what the owner said about the component, not a property of one view, and
    older views stay on record. So a newer view that does not repeat the limit does not
    withdraw it: the newest view that states one decides, a view of what exists before a
    plan. (Amounts are different: an amount describes the state its own view records, so
    it is never carried from one view to another.)
    """
    stated: dict = {}
    for n in ledger.get("nodes", []):
        budget = (n.get("cost_profile") or {}).get("budget") if isinstance(n, dict) else None
        if not budget:
            continue
        reality = n.get("reality", "AS_IS")
        rank = CURRENT_VIEWS.index(reality) if reality in CURRENT_VIEWS else -1
        held = stated.get(_component(n))
        if held is None or rank >= held[0]:
            stated[_component(n)] = (rank, n, budget)
    on_the_bill = {_component(n): n for n in _cost_views(ledger)[0]}
    return [{"node": on_the_bill.get(key, n), **budget} for key, (_, n, budget) in stated.items()]


def _cost_nodes(ledger: dict) -> list[dict]:
    return [n for n in _cost_views(ledger)[0] if n["cost_profile"].get("cost_bearing")]


def cost_amount_warnings(ledger: dict) -> list[str]:
    """Name the cost-bearing components nobody put a monthly amount on.

    A component whose amount is an open question for the owner is not counted:
    asking is the right record when the repository does not show the quantity.
    Once the owner has answered, the quantity is known and the amount is owed.
    A question belongs to the component, whichever of its views it names: the
    view on the bill may be newer than the one the question was asked about.
    """
    component = {n["id"]: _component(n) for n in ledger.get("nodes", []) if isinstance(n, dict) and n.get("id")}
    asked = {
        component.get(ref, ref)
        for u in ledger.get("unknowns", [])
        if isinstance(u, dict) and not u.get("answer")
        for ref in u.get("related_node_ids") or []
    }
    nodes = _cost_nodes(ledger)
    missing = [
        n["id"]
        for n in nodes
        if not n["cost_profile"].get("estimates") and _component(n) not in asked
    ]
    if not missing:
        return []
    shown = ", ".join(missing[:8]) + (f" and {len(missing) - 8} more" if len(missing) > 8 else "")
    return [
        f"COST AMOUNTS MISSING ({len(missing)} of {len(nodes)} cost-bearing components): {shown} have no "
        "monthly amount (cost_profile.estimates) and no open question to the owner; an amount may be an "
        "estimate when it says so; see common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md §2"
    ]


def _fmt(value) -> str:
    value = float(value)
    if value >= 100 or value == int(value):
        return f"{value:,.0f}"
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def _money(low, high, currency) -> str:
    if low is None or high is None:
        return "—"
    return (_fmt(low) if low == high else f"{_fmt(low)} to {_fmt(high)}") + f" {currency}"


def _source(amount: dict) -> str:
    label = BASIS_LABELS.get(amount.get("price_basis"), str(amount.get("price_basis")))
    refs = amount.get("pricing_evidence_ids") or []
    return label + (f" ({', '.join(refs)})" if refs else "")


def cost_picture(ledger: dict) -> dict:
    """The audited project's own monthly bill as far as the record carries amounts.

    Totals are per currency. ``AS_CONFIGURED`` adds what is paid before any
    traffic; the maximum adds each component's ``AT_CONFIGURED_MAXIMUM`` amount
    and, where it has none, its as-configured amount. Nothing is invented here:
    a component without an amount is counted as missing, not as zero. Each
    component is counted once (``_cost_views``) and has at most one stated
    budget (``_stated_budgets``). A plan is listed apart, outside every total:
    under ``planned`` when no record says the component exists, under
    ``plan_only_cost`` when it exists and only its plan carries a cost.
    """
    nodes = _cost_nodes(ledger)
    rows, totals, missing = [], {}, []
    for n in nodes:
        by: dict = {}
        for est in n["cost_profile"].get("estimates") or []:
            by.setdefault(est.get("currency"), {})[est.get("scenario")] = est
        if not by:
            missing.append(n)
        for currency, scenarios in by.items():
            rows.append({"node": n, "currency": currency, "scenarios": scenarios})
            floor = scenarios.get("AS_CONFIGURED")
            top = scenarios.get("AT_CONFIGURED_MAXIMUM") or floor
            total = totals.setdefault(
                currency,
                {"floor": [0.0, 0.0, 0], "maximum": [0.0, 0.0, 0], "recalled": False},
            )
            for key, est in (("floor", floor), ("maximum", top)):
                if est:
                    total[key][0] += est["monthly_low"]
                    total[key][1] += est["monthly_high"]
                    total[key][2] += 1
            if any(e.get("price_basis") != "PRICE_EVIDENCE" for e in scenarios.values()):
                total["recalled"] = True
    _, plans, plans_of_existing = _cost_views(ledger)
    budgets = _stated_budgets(ledger)
    planned = [n for n in plans if n["cost_profile"].get("cost_bearing")]
    plan_only_cost = [n for n in plans_of_existing if n["cost_profile"].get("cost_bearing")]
    return {
        "nodes": nodes, "rows": rows, "totals": totals, "missing": missing, "budgets": budgets,
        "planned": planned, "plan_only_cost": plan_only_cost,
    }


def _against_budget(budget: dict, low: float, high: float) -> str:
    limit = budget["monthly_amount"]
    stated = f"{_fmt(limit)} {budget['currency']} a month ({', '.join(budget.get('evidence_ids') or [])})"
    if limit <= 0:
        return f"{stated}."
    if low > limit:
        times = f"{low / limit:.1f}" if low / limit < 10 else f"{low / limit:,.0f}"
        upper = f"{high / limit:.1f}" if high / limit < 10 else f"{high / limit:,.0f}"
        return f"{stated}. The as-configured amount is {times if times == upper else times + ' to ' + upper} times that."
    if high <= limit:
        return f"{stated}. The as-configured amount is within it."
    return f"{stated}. The as-configured amount may exceed it."


def cost_lines(ledger: dict, open_findings: list[dict]) -> list[str]:
    """Report section: what the audited project costs to run, and how sure that is."""
    picture = cost_picture(ledger)
    money = []
    for f in open_findings:
        impact = f.get("cost_impact")
        exposure = (f.get("financial") or {}).get("exposure") or {}
        if impact:
            verb = "saved if fixed" if impact.get("effect") == "SAVED_IF_FIXED" else "at risk while open"
            money.append(
                (impact["monthly_high"], f"- {f['id']} · {f.get('severity')} · {str(f.get('title', '')).replace('|', '/')} — "
                 f"{verb}: {_money(impact['monthly_low'], impact['monthly_high'], impact['currency'])} a month · {_source(impact)}")
            )
        elif exposure.get("assessment") in ("QUANTITATIVE", "ESTIMATE") and exposure.get("high") is not None:
            label = BASIS_LABELS["PRICE_EVIDENCE" if exposure["assessment"] == "QUANTITATIVE" else "RECALLED_UNVERIFIED"]
            refs = exposure.get("pricing_evidence_ids") or []
            money.append(
                (exposure["high"], f"- {f['id']} · {f.get('severity')} · {str(f.get('title', '')).replace('|', '/')} — "
                 f"at risk while open: {_money(exposure.get('low', exposure['high']), exposure['high'], exposure.get('currency'))} "
                 f"per {exposure.get('period')} · {label}" + (f" ({', '.join(refs)})" if refs else ""))
            )
    if not (picture["nodes"] or picture["budgets"] or picture["planned"] or picture["plan_only_cost"] or money):
        return []
    lines = [
        "",
        "## What this project costs to run",
        "",
        "The project's own bill (servers, databases, paid services), worked out from what the repository "
        "configures. X-RAY does not read the cloud account or an invoice unless one is recorded as evidence, "
        "so each amount says where its price comes from. An amount marked ESTIMATE uses a price the session "
        "recalled: confirm it before acting on it.",
        "",
    ]
    if picture["rows"]:
        lines += [
            "| Component | As configured, a month | At the configured maximum, a month | At the stated load, a month | Price |",
            "|---|---|---|---|---|",
        ]
        for row in picture["rows"]:
            n, s = row["node"], row["scenarios"]
            cells = [
                _money(s[k]["monthly_low"], s[k]["monthly_high"], row["currency"]) if k in s else "—"
                for k in SCENARIOS
            ]
            sources = list(dict.fromkeys(_source(e) for e in s.values()))
            lines.append(
                f"| {n['id']} ({str(n.get('title', '')).replace('|', '/')}) | {' | '.join(cells)} | {'; '.join(sources)} |"
            )
        lines.append("")
        for currency, total in picture["totals"].items():
            floor, top = total["floor"], total["maximum"]
            note = " (ESTIMATE: at least one price is recalled)" if total["recalled"] else ""
            if floor[2]:
                lines.append(
                    f"- **As configured:** {_money(floor[0], floor[1], currency)} a month across {floor[2]} "
                    f"component{'' if floor[2] == 1 else 's'}{note}. This is paid before any traffic."
                )
            if top[2] and (top[0], top[1]) != (floor[0], floor[1]):
                lines.append(
                    f"- **At the configured maximum:** {_money(top[0], top[1], currency)} a month{note}. "
                    "Usage with no configured ceiling is not in this number."
                )
            for budget in picture["budgets"]:
                if budget["covers"] == "PROJECT" and budget["currency"] == currency and floor[2]:
                    lines.append(f"- **Stated budget for the project:** {_against_budget(budget, floor[0], floor[1])}")
    for budget in picture["budgets"]:
        own = [r for r in picture["rows"] if r["node"]["id"] == budget["node"]["id"] and r["currency"] == budget["currency"]]
        floor = own[0]["scenarios"].get("AS_CONFIGURED") if own else None
        if budget["covers"] == "COMPONENT":
            lines.append(
                f"- **Stated budget for {budget['node']['id']}:** "
                + (_against_budget(budget, floor["monthly_low"], floor["monthly_high"]) if floor
                   else f"{_fmt(budget['monthly_amount'])} {budget['currency']} a month ({', '.join(budget.get('evidence_ids') or [])}).")
            )
        elif budget["currency"] not in picture["totals"] or not picture["totals"][budget["currency"]]["floor"][2]:
            lines.append(
                f"- **Stated budget for the project:** {_fmt(budget['monthly_amount'])} {budget['currency']} a month "
                f"({', '.join(budget.get('evidence_ids') or [])}). No as-configured amount is recorded to hold against it."
            )
    if picture["missing"]:
        names = ", ".join(f"{n['id']} ({n.get('title', '')})" for n in picture["missing"][:10])
        more = f" and {len(picture['missing']) - 10} more" if len(picture["missing"]) > 10 else ""
        lines.append(
            f"- **No amount yet:** {len(picture['missing'])} of {len(picture['nodes'])} cost-bearing "
            f"component{'' if len(picture['nodes']) == 1 else 's'}: {names}{more}. They are not counted as zero."
        )
    if picture["planned"]:
        names = ", ".join(f"{n['id']} ({n.get('title', '')})" for n in picture["planned"][:10])
        more = f" and {len(picture['planned']) - 10} more" if len(picture["planned"]) > 10 else ""
        lines.append(f"- **Planned, not in these numbers:** {names}{more}. No record says they exist yet.")
    if picture["plan_only_cost"]:
        names = ", ".join(f"{n['id']} ({n.get('title', '')})" for n in picture["plan_only_cost"][:10])
        more = f" and {len(picture['plan_only_cost']) - 10} more" if len(picture["plan_only_cost"]) > 10 else ""
        lines.append(
            f"- **Cost recorded on the plan only, not in these numbers:** {names}{more}. "
            "They exist today, and the record of what exists puts no cost on them."
        )
    if picture["rows"]:
        lines += ["", "How each amount was worked out:", ""]
        for row in picture["rows"]:
            for key in SCENARIOS:
                est = row["scenarios"].get(key)
                if not est:
                    continue
                lines.append(
                    f"- {row['node']['id']}, {SCENARIO_TITLES[key]}: {'; '.join(est.get('assumptions') or [])}. "
                    + (f"Confirm with: {est['confirm_with']}." if est.get("confirm_with") else f"Price source: {', '.join(est.get('pricing_evidence_ids') or [])}.")
                )
    if money:
        lines += ["", "Money on open findings, largest first. Findings can overlap, so these are not added up.", ""]
        lines += [text for _, text in sorted(money, key=lambda item: -item[0])]
    return lines


def project_area_lines(ledger: dict, open_findings: list[dict]) -> list[str]:
    """Report lines: what kind of project this is and the areas derived from it."""

    def short(text: str, limit: int = 240) -> str:
        text = " ".join(str(text or "").split()).replace("|", "/")
        return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"

    profile, areas = project_profile(ledger), project_areas(ledger)
    lines = ["", "Areas specific to this project (`common/12_AUDIT_AREAS.md` §5), derived from the project itself:", ""]
    if profile is None and not areas:
        return lines + [
            "- None recorded: this audit asked only the questions every project gets, not the ones a "
            "specialist in this kind of project would add."
        ]
    lines.append(
        f"- Kind of project: {short(profile.get('rationale'), 400)}"
        if profile is not None
        else f"- Kind of project: not recorded (no `{PROJECT_PROFILE_SCOPE}` record)."
    )
    if not areas:
        lines.append("- No project-specific area was recorded.")
    for name, record in areas.items():
        n = sum(1 for f in open_findings if name in (f.get("project_areas") or []))
        lines.append(
            f"- {name}: review {record.get('review_status')} · {n} open finding{'' if n == 1 else 's'}"
            f" — {short(record.get('rationale'))}"
        )
    return lines


def resume_warnings(state: dict, ledger: dict) -> list[str]:
    """Make the concern discoverable when an older project resumes, without blocking it."""
    started = any(
        (state.get("stages") or {}).get(s, {}).get("status")
        not in (None, "NOT_STARTED")
        for s in ("01", "02", "03", "04", "05", "06")
    )
    if started and concern_assessment(ledger) is None:
        return [
            f"CONCERN NOT ASSESSED: {FINANCIAL} has no coverage record (scope_id {CONCERN_SCOPE}); "
            "see common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md"
        ]
    return []


def required_concern_issues(ledger: dict, required: list[str] | None) -> list[str]:
    """Policy-selected concerns (``required_concerns``) must be assessed before release.

    The financial concern is always required and has its own rules below; this
    covers the additional ones an owner opts into (SECURITY, PRIVACY, ...).
    """
    issues = []
    for name in required or []:
        if name == FINANCIAL:
            continue
        scope = "CONCERN:" + name
        items = [c for c in ledger.get("coverage", []) if c.get("scope_id") == scope]
        item = items[-1] if items else None
        if item is None:
            issues.append(f"RELEASE PASS requires a {scope} coverage record")
        elif (
            item.get("review_status") not in ("COMPLETE", "NOT_APPLICABLE")
            or not item.get("rationale", "").strip()
        ):
            issues.append(
                f"RELEASE PASS requires {scope} review_status COMPLETE or NOT_APPLICABLE with rationale"
            )
    return issues


def release_rules(ledger: dict, required: list[str] | None = None) -> list[str]:
    """Extra production-readiness rules applied only to a 06->RELEASE PASS."""
    issues = required_concern_issues(ledger, required)
    item = concern_assessment(ledger)
    if item is None:
        issues.append(f"RELEASE PASS requires a {CONCERN_SCOPE} coverage record")
    elif (
        item.get("review_status") not in ("COMPLETE", "NOT_APPLICABLE")
        or not item.get("rationale", "").strip()
    ):
        issues.append(
            f"RELEASE PASS requires {CONCERN_SCOPE} review_status COMPLETE or NOT_APPLICABLE with rationale"
        )
    controls = _controls(ledger)
    built_verified = {
        n.get("entity_id")
        for n in controls.values()
        if n.get("reality") in ("AS_BUILT", "AS_IS")
        and n["control"]["status"] == "VERIFIED"
    }
    for nid, node in controls.items():
        c = node["control"]
        if not c.get("required_by"):
            continue
        if node.get("reality") in ("AS_BUILT", "AS_IS") and c["status"] != "VERIFIED":
            issues.append(
                f"RELEASE PASS: required control {nid} ({c['kind']}) is {c['status']}, not VERIFIED"
            )
        if (
            node.get("reality") == "TO_BE"
            and node.get("entity_id") not in built_verified
        ):
            issues.append(
                f"RELEASE PASS: required TO_BE control {nid} ({c['kind']}) has no VERIFIED "
                "AS_BUILT/AS_IS view with the same entity_id"
            )
    return issues
