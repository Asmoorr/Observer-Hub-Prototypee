from typing import Dict


def normalize_issue_event(payload: Dict) -> Dict:
    """Extract minimal fields for the prototype."""
    issue = payload.get("issue", {})
    repo = payload.get("repository", {})
    sender = payload.get("sender", {})
    return {
        "repo_full_name": repo.get("full_name"),
        "issue_number": issue.get("number"),
        "issue_title": issue.get("title"),
        "issue_body": issue.get("body"),
        "issue_url": issue.get("html_url"),
        "author_login": issue.get("user", {}).get("login"),
        "sender_login": sender.get("login"),
    }
