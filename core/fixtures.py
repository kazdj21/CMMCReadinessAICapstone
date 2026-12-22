"""Fictional demonstration workspaces for guided app exploration.

The records and seeded review states are illustrative scenarios only. They are
not evidence of measured maturity, implementation, or CMMC compliance.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
from uuid import uuid5, NAMESPACE_URL

from .storage import EMPTY_WORKSPACE


def _id(value: str) -> str:
    """Use stable fixture identifiers so references survive regeneration."""
    return str(uuid5(NAMESPACE_URL, "crai-fixture:" + value))


def _asset(key: str, name: str, asset_type: str, description: str,
           category: str, scope_justification: str,
           review_status: str = "proposed") -> dict:
    return {
        "asset_id": _id(key),
        "name": name,
        "type": asset_type,
        "description": description,
        "proposed_category": category,
        "scope_justification": scope_justification,
        "review_status": review_status,
    }


def _evidence(key: str, title: str, description: str, evidence_type: str,
              asset_keys: tuple[str, ...], collection_date: str,
              source_reference: str, notes: str) -> dict:
    return {
        "evidence_id": _id(key),
        "title": title,
        "description": description,
        "evidence_type": evidence_type,
        "asset_ids": [_id(asset_key) for asset_key in asset_keys],
        "collection_date": collection_date,
        "source_reference": source_reference,
        "notes": f"Fictional demo record. {notes}",
        "revision": 1,
        "created_at": f"{collection_date}T12:00:00+00:00",
    }


def _mapping(key: str, evidence_key: str, objective_id: str,
             status: str, rationale: str, reviewer_notes: str = "") -> dict:
    """Build a stable illustrative association and simulated review state."""
    if not reviewer_notes:
        reviewer_notes = {
            "accepted": "Demo review: topical association accepted; implementation and sufficiency were not determined.",
            "pending": "",
            "needs_clarification": "Demo review: clarify the scenario detail before deciding whether this association is relevant.",
            "rejected": "Demo review: this candidate association was declined because the record does not address this objective.",
        }[status]
    timestamp = "2026-12-01T12:00:00+00:00"
    return {
        "mapping_id": _id(key),
        "evidence_id": _id(evidence_key),
        "requirement_id": objective_id.split("[", 1)[0],
        "objective_id": objective_id,
        "proposed_by": "fictional_demo",
        "review_status": status,
        "reviewer_notes": reviewer_notes,
        "rationale": rationale,
        "created_at": timestamp,
        "updated_at": timestamp,
    }


FIXTURES = {
    "organization_a": {
        "organization": {
            "organization_id": _id("org-a"),
            "name": "Pacific Shield Engineering LLC",
            "industry": "Defense construction",
            "description": "Fictional 35-person supplier scenario with a mostly documented Windows and cloud environment, plus several open review items.",
            "assessment_boundary": "Scenario boundary includes corporate business systems and managed endpoints used by engineering staff; CUI flows and cloud service responsibilities still need confirmation.",
            "target_baseline": "CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2 (reference baseline)",
            "employee_count": 35,
            "technology_environment": "Microsoft 365, Windows endpoints, identity provider, engineering project repository, and managed firewall",
        },
        "assets": [
            _asset("asset-a1", "Managed Windows endpoint fleet", "Endpoint", "Fictional staff laptops and workstations used for engineering and administrative work.", "CUI Asset", "Scenario assumes some users access project information; the actual data flow is unverified."),
            _asset("asset-a2", "Microsoft 365 tenant", "Cloud service", "Fictional collaboration and identity tenant used by staff.", "Security Protection Asset", "Provides identity and security functions; service scope and shared responsibilities require confirmation.", "reviewed"),
            _asset("asset-a3", "Engineering project repository", "File repository", "Fictional repository containing project files and design records.", "CUI Asset", "Scenario assumes the repository may contain CUI; content and boundary require confirmation."),
            _asset("asset-a4", "Remote access gateway", "Network service", "Fictional gateway used by employees and approved vendors for remote access.", "Security Protection Asset", "Supports remote access to in-scope systems; configuration ownership is recorded as reviewed.", "reviewed"),
        ],
        "evidence": [
            _evidence("evidence-a1", "Q4 privileged account review and approvals", "A quarterly worksheet lists 14 administrator accounts, named owners, business justifications, and manager approvals. Two unnecessary roles have removal tickets; one emergency account has no current owner recorded.", "Administrative record", ("asset-a2",), "2026-10-02", "Fictional access review worksheet PS-AR-04", "The emergency-account owner and closure evidence remain open."),
            _evidence("evidence-a2", "Remote access MFA policy and configuration export", "The policy requires MFA for remote access. A fictional identity-provider export shows enforcement for the administrator group and two accounts in a standard-user exception group without documented expiry dates.", "Configuration", ("asset-a2", "asset-a4"), "2026-10-08", "Fictional identity export PS-ID-17", "The exception group membership and review date need clarification."),
            _evidence("evidence-a3", "Annual security awareness roster and course outline", "The course outline covers phishing, reporting suspicious activity, and handling project information. The roster shows 31 of 35 employees completed the course; four reminders are open.", "Training record", ("asset-a1",), "2026-10-14", "Fictional training export PS-TR-2026", "Completion is not evidence that training content was effective."),
            _evidence("evidence-a4", "Endpoint protection deployment and health report", "A monthly report lists 35 managed endpoints: 32 show active anti-malware protection, two have stale signatures, and one agent is disabled with a remediation ticket assigned.", "Log or monitoring record", ("asset-a1",), "2026-10-21", "Fictional endpoint report PS-EP-10", "Three endpoint exceptions remain unresolved in this scenario."),
            _evidence("evidence-a5", "Workstation baseline and asset inventory", "The approved workstation baseline records supported operating-system versions and selected security settings. The inventory lists 35 endpoints; three lack a named owner and one model is not covered by the baseline.", "Administrative record", ("asset-a1",), "2026-10-28", "Fictional baseline and inventory PS-CM-02", "The unmatched model and missing owners are follow-up items."),
            _evidence("evidence-a6", "Ransomware tabletop exercise summary", "A fictional tabletop record describes initial detection, escalation, isolation of a test endpoint, and restoration from a backup. The report includes an action list; ownership for one recovery task is unresolved.", "Assessment record", ("asset-a1", "asset-a3"), "2026-11-04", "Fictional exercise report PS-IR-01", "This is an exercise narrative, not proof of operational response performance."),
            _evidence("evidence-a7", "Remote access sign-in sample", "A 30-day export contains user sign-ins, timestamps, source addresses, and gateway results. Two vendor sessions are present without a linked approval ticket in the sample.", "Log or monitoring record", ("asset-a4",), "2026-11-11", "Fictional gateway export PS-LOG-11", "The sample and ticket linkage need human review."),
            _evidence("evidence-a8", "Network boundary diagram and firewall rule review", "The fictional diagram shows the external gateway, office network, and engineering repository segment. The rule review lists inbound and outbound controls, but the diagram does not explain how encrypted traffic is protected at every boundary.", "Procedure", ("asset-a3", "asset-a4"), "2026-11-18", "Fictional network review PS-NET-03", "Protection details and the repository segment boundary remain open questions."),
        ],
        "mappings": [
            _mapping("mapping-a1", "evidence-a1", "AC.L2-3.1.5[a]", "accepted", "The worksheet identifies privileged accounts and their owners."),
            _mapping("mapping-a2", "evidence-a1", "AC.L2-3.1.5[b]", "needs_clarification", "Approvals and removal tickets relate to least-privilege access; clarify the emergency account exception."),
            _mapping("mapping-a3", "evidence-a2", "IA.L2-3.5.3[c]", "accepted", "The configuration export describes MFA for network access to privileged accounts."),
            _mapping("mapping-a4", "evidence-a2", "IA.L2-3.5.3[d]", "needs_clarification", "The standard-account exception group leaves actual enforcement unclear."),
            _mapping("mapping-a5", "evidence-a2", "AC.L2-3.1.12[c]", "pending", "The policy and gateway configuration may relate to controlling remote access sessions."),
            _mapping("mapping-a6", "evidence-a3", "AT.L2-3.2.1[c]", "accepted", "The course outline and roster concern awareness of security risks."),
            _mapping("mapping-a7", "evidence-a3", "AT.L2-3.2.1[d]", "accepted", "The course outline includes applicable handling and reporting procedures."),
            _mapping("mapping-a8", "evidence-a4", "SI.L2-3.14.2[b]", "accepted", "The health report describes endpoint malicious-code protection deployment and exceptions."),
            _mapping("mapping-a9", "evidence-a4", "SI.L2-3.14.4[a]", "pending", "Signature freshness may relate to updating protection mechanisms."),
            _mapping("mapping-a10", "evidence-a5", "CM.L2-3.4.1[a]", "accepted", "The approved workstation baseline is relevant to establishing a baseline configuration."),
            _mapping("mapping-a11", "evidence-a5", "CM.L2-3.4.1[d]", "accepted", "The endpoint inventory is relevant to establishing a system inventory."),
            _mapping("mapping-a12", "evidence-a6", "IR.L2-3.6.1[c]", "accepted", "The exercise discusses detection as part of incident handling."),
            _mapping("mapping-a13", "evidence-a6", "IR.L2-3.6.1[e]", "accepted", "The exercise records endpoint isolation and containment discussion."),
            _mapping("mapping-a14", "evidence-a6", "IR.L2-3.6.1[f]", "needs_clarification", "The exercise mentions restoration, but the recovery task owner is unresolved."),
            _mapping("mapping-a15", "evidence-a7", "AU.L2-3.3.1[c]", "accepted", "The export contains generated sign-in and gateway event records."),
            _mapping("mapping-a16", "evidence-a7", "AC.L2-3.1.12[d]", "pending", "The session sample may relate to monitoring remote access."),
            _mapping("mapping-a17", "evidence-a8", "SC.L2-3.13.1[a]", "accepted", "The diagram identifies the external system boundary."),
            _mapping("mapping-a18", "evidence-a8", "SC.L2-3.13.1[e]", "accepted", "The firewall review describes controls at the external boundary."),
            _mapping("mapping-a19", "evidence-a8", "SC.L2-3.13.1[g]", "pending", "Protection at the boundary is mentioned but the mechanism is not fully described."),
        ],
    },
    "organization_b": {
        "organization": {
            "organization_id": _id("org-b"),
            "name": "Meridian Industrial Systems LLC",
            "industry": "Industrial manufacturing",
            "description": "Fictional 75-person manufacturer scenario with a mixed IT and operational technology environment and several unresolved access and vulnerability items.",
            "assessment_boundary": "Scenario includes manufacturing business IT and selected production networks; vendor paths and operational technology scope remain under review.",
            "target_baseline": "CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2 (reference baseline)",
            "employee_count": 75,
            "technology_environment": "Windows and Linux endpoints, production workstations, segmented networks, vendor remote access, and plant access controls",
        },
        "assets": [
            _asset("asset-b1", "Production control workstation cluster", "Workstation", "Fictional workstations used by production operators and engineering staff.", "Specialized Asset", "The workstation function and CUI data flow need validation before the category is finalized."),
            _asset("asset-b2", "Plant IT identity tenant", "Identity service", "Fictional identity and administrator service used by plant IT.", "Security Protection Asset", "Provides authentication and administration functions for scenario systems.", "reviewed"),
            _asset("asset-b3", "Engineering file server and backup store", "Server", "Fictional engineering repository and associated backup storage.", "CUI Asset", "Scenario assumes engineering files may contain CUI; storage and backup flows need confirmation."),
            _asset("asset-b4", "North plant network boundary", "Network", "Fictional perimeter gateway and internal production segments.", "Security Protection Asset", "Provides boundary and internal network protection functions.", "reviewed"),
        ],
        "evidence": [
            _evidence("evidence-b1", "Plant network zones and firewall rule export", "A diagram shows the external vendor gateway, business network, and two production segments. The export contains inbound and outbound rules; seven vendor VPN rules are enabled, and one internal segment's monitoring owner is not identified.", "Configuration", ("asset-b1", "asset-b4"), "2026-09-19", "Fictional network package MI-NET-09", "Vendor paths and internal monitoring ownership require follow-up."),
            _evidence("evidence-b2", "Vendor remote access session report", "A monthly report lists five named vendor accounts and session start and end times. Two overnight sessions lack a linked work order; a plant administrator is checking the tickets.", "Log or monitoring record", ("asset-b2", "asset-b4"), "2026-09-26", "Fictional vendor access export MI-VPN-09", "The scenario does not establish whether the two sessions were unauthorized."),
            _evidence("evidence-b3", "Privileged account recertification worksheet", "The plant IT review lists 18 administrator and service accounts, their owners, and review dates. Four accounts are marked for removal; two removal tickets remain open and one service account has no named business owner.", "Administrative record", ("asset-b2",), "2026-10-03", "Fictional account worksheet MI-AC-10", "The service account ownership gap is unresolved."),
            _evidence("evidence-b4", "Endpoint anti-malware coverage report", "The monthly report covers 49 managed endpoints: 46 active, two not seen for 14 days, and one maintenance image with an approved-looking but undated exception. Three remediation tickets are listed.", "Log or monitoring record", ("asset-b1",), "2026-10-10", "Fictional endpoint report MI-EDR-10", "The exception approval and disconnected endpoints need review."),
            _evidence("evidence-b5", "Production area visitor and badge register", "The register records 30 visitor entries with host, badge number, and escort fields. Two entries have no departure time; one includes an escort name but no return confirmation.", "Administrative record", ("asset-b1",), "2026-10-17", "Fictional visitor register MI-PE-10", "Missing exit details are retained as scenario follow-up items."),
            _evidence("evidence-b6", "Production ransomware tabletop report", "A tabletop scenario covers an infected engineering workstation, detection, isolation, recovery coordination, and communication with plant leadership. The escalation contact list is older than the exercise date.", "Assessment record", ("asset-b1", "asset-b3"), "2026-10-24", "Fictional exercise record MI-IR-02", "The exercise was discussion-based; no live recovery test is claimed."),
            _evidence("evidence-b7", "Monthly vulnerability scan and remediation tracker", "The tracker records monthly scans for 49 business endpoints and 12 open findings with owners and target dates. It notes that two production workstations were excluded pending a maintenance window.", "Assessment record", ("asset-b1", "asset-b3"), "2026-11-01", "Fictional scan tracker MI-RA-11", "The excluded production workstations and overdue findings need review."),
            _evidence("evidence-b8", "Change-control board sample", "A sample contains six change tickets, including an approved firmware update with a rollback plan. Two emergency changes have implementation notes but no recorded post-change review.", "Administrative record", ("asset-b1", "asset-b4"), "2026-11-08", "Fictional change register MI-CM-11", "Two emergency change records are incomplete in this scenario."),
        ],
        "mappings": [
            _mapping("mapping-b1", "evidence-b1", "SC.L2-3.13.1[a]", "accepted", "The diagram identifies the external system boundary."),
            _mapping("mapping-b2", "evidence-b1", "SC.L2-3.13.1[b]", "accepted", "The diagram identifies key internal production segments."),
            _mapping("mapping-b3", "evidence-b1", "SC.L2-3.13.1[e]", "accepted", "The ruleset concerns controlling communications at the external boundary."),
            _mapping("mapping-b4", "evidence-b1", "SC.L2-3.13.1[d]", "needs_clarification", "Internal monitoring is mentioned but the responsible owner and coverage are unclear."),
            _mapping("mapping-b5", "evidence-b2", "AC.L2-3.1.12[c]", "pending", "The vendor session report may relate to controlling remote access sessions."),
            _mapping("mapping-b6", "evidence-b2", "AC.L2-3.1.12[d]", "accepted", "The report records remote session activity and timing."),
            _mapping("mapping-b7", "evidence-b3", "AC.L2-3.1.5[a]", "accepted", "The worksheet identifies privileged accounts and owners."),
            _mapping("mapping-b8", "evidence-b3", "AC.L2-3.1.5[b]", "needs_clarification", "Removal tickets relate to least privilege; resolve the ownerless service account."),
            _mapping("mapping-b9", "evidence-b4", "SI.L2-3.14.2[b]", "accepted", "The endpoint report describes malicious-code protection deployment and exceptions."),
            _mapping("mapping-b10", "evidence-b4", "SI.L2-3.14.4[a]", "pending", "The report may relate to update status, but signature freshness is not included."),
            _mapping("mapping-b11", "evidence-b4", "AT.L2-3.2.1[d]", "rejected", "The report covers endpoint protection status, not personnel awareness of security policies."),
            _mapping("mapping-b12", "evidence-b5", "PE.L2-3.10.3[a]", "accepted", "The escort field and register concern visitor escorting."),
            _mapping("mapping-b13", "evidence-b5", "PE.L2-3.10.3[b]", "accepted", "The visitor register records activity, with some missing departure details."),
            _mapping("mapping-b14", "evidence-b5", "PE.L2-3.10.4[a]", "accepted", "The register is a record of physical access activity."),
            _mapping("mapping-b15", "evidence-b6", "IR.L2-3.6.1[c]", "accepted", "The tabletop describes incident detection decisions."),
            _mapping("mapping-b16", "evidence-b6", "IR.L2-3.6.1[e]", "accepted", "The scenario covers isolating the affected workstation."),
            _mapping("mapping-b17", "evidence-b7", "RA.L2-3.11.2[a]", "accepted", "The tracker states a monthly scan frequency for business endpoints."),
            _mapping("mapping-b18", "evidence-b7", "RA.L2-3.11.3[b]", "needs_clarification", "Open findings and target dates are listed, but remediation outcomes are not established."),
            _mapping("mapping-b19", "evidence-b8", "CM.L2-3.4.3[a]", "accepted", "The change tickets track system changes."),
            _mapping("mapping-b20", "evidence-b8", "CM.L2-3.4.3[c]", "accepted", "The board sample includes approval records for changes."),
            _mapping("mapping-b21", "evidence-b8", "CM.L2-3.4.3[b]", "needs_clarification", "Post-change review is missing for two emergency changes."),
        ],
    },
    "organization_c": {
        "organization": {
            "organization_id": _id("org-c"),
            "name": "Sentinel Technical Services LLC",
            "industry": "Defense subcontracting",
            "description": "Fictional 12-person cloud-first subcontractor scenario with useful records but conflicting MFA statements and unresolved service boundaries.",
            "assessment_boundary": "Cloud business applications, managed endpoints, and provider responsibilities are proposed for review; data flows and included services are not yet settled.",
            "target_baseline": "CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2 (reference baseline)",
            "employee_count": 12,
            "technology_environment": "Cloud collaboration and file services, identity provider, managed laptops, external IT provider, and SaaS audit logging",
        },
        "assets": [
            _asset("asset-c1", "Cloud collaboration and file tenant", "Cloud service", "Fictional hosted collaboration and project file services.", "CUI Asset", "Scenario assumes project files may be stored here; provider and data-flow boundaries are unresolved."),
            _asset("asset-c2", "Identity provider and MFA service", "Identity service", "Fictional identity tenant and authentication policies.", "Security Protection Asset", "Supports access to the cloud service and managed endpoints.", "reviewed"),
            _asset("asset-c3", "Managed employee laptops", "Endpoint", "Fictional laptops assigned to employees and administrators.", "CUI Asset", "Some users may access project information; the scenario does not assert that every device stores CUI."),
        ],
        "evidence": [
            _evidence("evidence-c1", "Cloud boundary diagram and provider responsibility worksheet", "The diagram includes the collaboration tenant, file storage, managed laptops, and an external support provider. It does not show all data flows or identify which provider services are inside the proposed assessment boundary.", "Administrative record", ("asset-c1", "asset-c2", "asset-c3"), "2026-09-22", "Fictional boundary worksheet ST-SCOPE-01", "Service responsibilities and CUI flow assumptions remain unresolved."),
            _evidence("evidence-c2", "MFA policy and identity-provider settings", "The written policy says all remote employees use MFA. The fictional settings export shows MFA for privileged accounts but also lists two standard-user identities in a bypass group.", "Configuration", ("asset-c2",), "2026-09-29", "Fictional identity export ST-ID-09", "This conflicts with the broad statement in the policy."),
            _evidence("evidence-c3", "Remote access exception requests", "Two exception requests identify service identities that bypass the standard MFA challenge. Neither request includes a current business owner or an expiration date, and the requests do not state whether the identities can access project files.", "Administrative record", ("asset-c1", "asset-c2"), "2026-10-06", "Fictional exception register ST-EX-10", "Access scope, ownership, and review dates require clarification."),
            _evidence("evidence-c4", "User lifecycle tickets and access review", "A monthly review lists 12 active users and two recent departures. Both departure tickets record account disablement; one new-user ticket has no manager approval attached, and a shared support identity appears in the account list.", "Administrative record", ("asset-c1", "asset-c2"), "2026-10-13", "Fictional lifecycle export ST-AC-10", "The shared identity and missing approval need follow-up."),
            _evidence("evidence-c5", "SaaS audit event sample and retention setting", "A sample contains sign-ins and administrator role changes with user and timestamp fields. The tenant setting shows 90-day retention, while two legacy application events omit a user identifier.", "Log or monitoring record", ("asset-c1",), "2026-10-20", "Fictional SaaS audit sample ST-AU-10", "The legacy event format and retention scope need review."),
            _evidence("evidence-c6", "Security awareness completion export", "The fictional course outline covers phishing, reporting, and the organization's security procedures. Ten of 12 employees completed it; two reminders are open and no role-specific training record is included.", "Training record", ("asset-c3",), "2026-10-27", "Fictional training export ST-TR-10", "This is a completion record, not an assessment of learning outcomes."),
            _evidence("evidence-c7", "Vulnerability scan and remediation register", "A monthly report lists laptop and cloud-application findings, severity, owners, and target dates. Two high-priority items are past target; one cloud service was not scanned because the provider's coverage is unclear.", "Assessment record", ("asset-c1", "asset-c3"), "2026-11-03", "Fictional scan register ST-RA-11", "Provider scanning scope and overdue items require review."),
            _evidence("evidence-c8", "Provider incident-response exercise and escalation matrix", "A tabletop record shows the company and its IT provider discussing a compromised account, containment, and customer notification. The matrix names provider and company contacts, but one number is outdated and no live recovery test is described.", "Assessment record", ("asset-c1", "asset-c2"), "2026-11-10", "Fictional exercise record ST-IR-11", "The outdated contact and recovery responsibilities are open items."),
        ],
        "mappings": [
            _mapping("mapping-c1", "evidence-c1", "SC.L2-3.13.1[a]", "needs_clarification", "The diagram may define the external boundary, but service and data-flow scope is incomplete."),
            _mapping("mapping-c2", "evidence-c2", "IA.L2-3.5.3[c]", "accepted", "The settings export describes MFA for network access to privileged accounts."),
            _mapping("mapping-c3", "evidence-c2", "IA.L2-3.5.3[d]", "needs_clarification", "The bypass group conflicts with the stated policy for standard accounts."),
            _mapping("mapping-c4", "evidence-c3", "IA.L2-3.5.3[d]", "pending", "The exception register may clarify MFA coverage for non-privileged network access."),
            _mapping("mapping-c5", "evidence-c3", "CM.L2-3.4.1[a]", "rejected", "The exception register concerns access exceptions, not a system baseline configuration."),
            _mapping("mapping-c6", "evidence-c4", "AC.L2-3.1.1[a]", "accepted", "The lifecycle review identifies active users and recent departures."),
            _mapping("mapping-c7", "evidence-c4", "AC.L2-3.1.1[d]", "needs_clarification", "Provisioning and offboarding are relevant to access limitation; the missing approval and shared identity need review."),
            _mapping("mapping-c8", "evidence-c5", "AU.L2-3.3.1[c]", "accepted", "The sample contains generated audit records for sign-ins and administrator changes."),
            _mapping("mapping-c9", "evidence-c5", "AU.L2-3.3.1[f]", "pending", "The retention setting may relate to retaining audit records as defined; scope needs confirmation."),
            _mapping("mapping-c10", "evidence-c5", "AU.L2-3.3.2[b]", "needs_clarification", "Some events identify users, but the legacy records omit user identifiers."),
            _mapping("mapping-c11", "evidence-c6", "AT.L2-3.2.1[c]", "accepted", "The course outline concerns awareness of security risks."),
            _mapping("mapping-c12", "evidence-c6", "AT.L2-3.2.1[d]", "accepted", "The outline and completion export concern awareness of applicable security procedures."),
            _mapping("mapping-c13", "evidence-c7", "RA.L2-3.11.2[a]", "accepted", "The report describes a monthly scan schedule."),
            _mapping("mapping-c14", "evidence-c7", "RA.L2-3.11.3[a]", "accepted", "The report lists identified vulnerabilities and their severity."),
            _mapping("mapping-c15", "evidence-c7", "RA.L2-3.11.3[b]", "needs_clarification", "Open and overdue findings are listed, but remediation outcomes are not established."),
            _mapping("mapping-c16", "evidence-c8", "IR.L2-3.6.3[a]", "accepted", "The tabletop is relevant to testing incident-response capability."),
            _mapping("mapping-c17", "evidence-c8", "IR.L2-3.6.2[c]", "needs_clarification", "The escalation matrix names contacts, but the outdated number needs validation."),
        ],
    },
}


def load_fixture(name: str) -> dict:
    """Return a deep-copied workspace so callers cannot mutate the templates."""
    if name not in FIXTURES:
        raise KeyError(f"unknown fixture: {name}")
    result = deepcopy(EMPTY_WORKSPACE)
    result.update(deepcopy(FIXTURES[name]))
    return result


def write_fixtures(directory: str | Path) -> None:
    """Write human-readable fixture snapshots for reproducible demos/tests."""
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    for name in FIXTURES:
        (root / f"{name}.json").write_text(json.dumps(load_fixture(name), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
