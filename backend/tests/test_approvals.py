

def test_all_tab_lists_every_status(client, db):
    """UAT-019: the Approvals "All" tab sends status_filter= (empty); it meant every status, not a 422."""
    from tests.factories import auth_headers, make_user
    from app.models.identity import UserRole

    admin = make_user(db, UserRole.admin)
    assert client.get("/api/v1/approvals?status_filter=", headers=auth_headers(admin)).status_code == 200
    assert client.get("/api/v1/approvals", headers=auth_headers(admin)).status_code == 200
    assert client.get("/api/v1/approvals?status_filter=nonsense", headers=auth_headers(admin)).status_code == 422
