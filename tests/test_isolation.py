def test_organization_isolation(client, auth_header):
    other = client.post(
        "/api/auth/register",
        json={
            "email": "other@example.com",
            "password": "StrongPass123",
            "full_name": "Other User",
            "organization_name": "Other Org",
        },
    )
    assert other.status_code == 200
    other_header = {"Authorization": f"Bearer {other.json()['access_token']}"}

    demo_projects = client.get("/api/projects", headers=auth_header).json()
    assert demo_projects
    project_id = demo_projects[0]["id"]

    forbidden = client.get(f"/api/projects/{project_id}", headers=other_header)
    assert forbidden.status_code == 404

    other_projects = client.get("/api/projects", headers=other_header).json()
    assert all(item["id"] != project_id for item in other_projects)
