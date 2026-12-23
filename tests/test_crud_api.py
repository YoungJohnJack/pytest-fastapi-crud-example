import time
import uuid

import pytest


def test_root(test_client):
    response = test_client.get("/api/healthchecker")
    assert response.status_code == 200
    assert response.json() == {"message": "The API is LIVE!!"}


def test_create_get_user(test_client, user_payload):
    response = test_client.post("/api/users/", json=user_payload)
    response_json = response.json()
    assert response.status_code == 201

    # Get the created user
    response = test_client.get(f"/api/users/{user_payload['id']}")
    assert response.status_code == 200
    response_json = response.json()
    assert response_json["Status"] == "Success"
    assert response_json["User"]["id"] == user_payload["id"]
    assert response_json["User"]["address"] == "123 Farmville"
    assert response_json["User"]["first_name"] == "John"
    assert response_json["User"]["last_name"] == "Doe"


def test_create_update_user(test_client, user_payload, user_payload_updated):
    response = test_client.post("/api/users/", json=user_payload)
    response_json = response.json()
    assert response.status_code == 201

    # Update the created user
    time.sleep(
        1
    )  # Sleep for 1 second to ensure updatedAt is different (datetime precision is low in SQLite)
    response = test_client.patch(
        f"/api/users/{user_payload['id']}", json=user_payload_updated
    )
    response_json = response.json()
    assert response.status_code == 202
    assert response_json["Status"] == "Success"
    assert response_json["User"]["id"] == user_payload["id"]
    assert response_json["User"]["address"] == "321 Farmville"
    assert response_json["User"]["first_name"] == "Jane"
    assert response_json["User"]["last_name"] == "Doe"
    assert response_json["User"]["activated"] is True
    assert (
        response_json["User"]["updatedAt"] is not None
        and response_json["User"]["updatedAt"] > response_json["User"]["createdAt"]
    )


def test_create_delete_user(test_client, user_payload):
    response = test_client.post("/api/users/", json=user_payload)
    response_json = response.json()
    assert response.status_code == 201

    # Delete the created user
    response = test_client.delete(f"/api/users/{user_payload['id']}")
    response_json = response.json()
    assert response.status_code == 202
    assert response_json["Status"] == "Success"
    assert response_json["Message"] == "User deleted successfully"

    # Get the deleted user
    response = test_client.get(f"/api/users/{user_payload['id']}")
    assert response.status_code == 404
    response_json = response.json()
    assert response_json["detail"] == f"No User with this id: `{user_payload['id']}` found"


def test_get_user_not_found(test_client, user_id):
    response = test_client.get(f"/api/users/{user_id}")
    assert response.status_code == 404
    response_json = response.json()
    assert response_json["detail"] == f"No User with this id: `{user_id}` found"


def test_create_user_wrong_payload(test_client):
    response = test_client.post("/api/users/", json={})
    assert response.status_code == 422


def test_update_user_wrong_payload(test_client, user_id, user_payload_updated):
    user_payload_updated["first_name"] = (
        True  # first_name should be a string not a boolean
    )
    response = test_client.patch(f"/api/users/{user_id}", json=user_payload_updated)
    assert response.status_code == 422
    response_json = response.json()
    assert response_json == {
        "detail": [
            {
                "type": "string_type",
                "loc": ["body", "first_name"],
                "msg": "Input should be a valid string",
                "input": True,
            }
        ]
    }


def test_update_user_doesnt_exist(test_client, user_id, user_payload_updated):
    response = test_client.patch(f"/api/users/{user_id}", json=user_payload_updated)
    assert response.status_code == 404
    response_json = response.json()
    assert response_json["detail"] == f"No User with this id: `{user_id}` found"


# ---------------------------------------------------------------------------
# GET /api/users/ list endpoint: search / activated filter / pagination
# ---------------------------------------------------------------------------


def _unique_tag() -> str:
    """Unique lowercase tag so assertions don't depend on other rows in the DB."""
    return "qx" + uuid.uuid4().hex[:10]


def _create_user(test_client, first_name, last_name, activated=False) -> str:
    user_id = str(uuid.uuid4())
    response = test_client.post(
        "/api/users/",
        json={
            "id": user_id,
            "first_name": first_name,
            "last_name": last_name,
            "activated": activated,
        },
    )
    assert response.status_code == 201
    return user_id


def _list_users(test_client, **params):
    response = test_client.get("/api/users/", params=params)
    assert response.status_code == 200
    body = response.json()
    assert body["results"] == len(body["users"])
    return body


def _ids(body) -> list:
    return [u["id"] for u in body["users"]]


def test_list_users_default_response_structure(test_client):
    _create_user(test_client, f"{_unique_tag()}Ann", "Smith")

    response = test_client.get("/api/users/")
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"status", "results", "users"}
    assert body["status"] == "Success"
    assert 1 <= body["results"] <= 10  # default limit is 10
    assert body["results"] == len(body["users"])


def test_list_users_search_matches_first_or_last_name(test_client):
    tag = _unique_tag()
    by_first = _create_user(test_client, f"{tag}Ann", "Smith")
    by_last = _create_user(test_client, "Bob", f"{tag}Lee")
    _create_user(test_client, "Carl", "Other")

    body = _list_users(test_client, search=tag)
    assert set(_ids(body)) == {by_first, by_last}


def test_list_users_search_is_case_insensitive(test_client):
    tag = _unique_tag()
    user_a = _create_user(test_client, f"{tag}Ann", "Smith")
    user_b = _create_user(test_client, "Bob", f"{tag.upper()}Lee")

    for keyword in (tag, tag.upper(), tag.capitalize()):
        body = _list_users(test_client, search=keyword)
        assert set(_ids(body)) == {user_a, user_b}


def test_list_users_search_strips_whitespace(test_client):
    tag = _unique_tag()
    user_a = _create_user(test_client, f"{tag}Ann", "Smith")

    body = _list_users(test_client, search=f"   {tag}  ")
    assert _ids(body) == [user_a]


def test_list_users_blank_search_means_no_filter(test_client):
    _create_user(test_client, f"{_unique_tag()}Ann", "Smith")

    unfiltered = _list_users(test_client, limit=100)
    blank = _list_users(test_client, limit=100, search="    ")
    assert blank["results"] >= 1
    assert _ids(blank) == _ids(unfiltered)


def test_list_users_search_no_match_returns_empty(test_client):
    tag = _unique_tag()
    _create_user(test_client, f"{tag}Ann", "Smith")

    body = _list_users(test_client, search=f"{tag}nomatch")
    assert body["status"] == "Success"
    assert body["results"] == 0
    assert body["users"] == []


def test_list_users_search_wildcards_are_literal(test_client):
    tag = _unique_tag()
    _create_user(test_client, f"{tag}Ann", "Smith")

    for keyword in (f"{tag}%", f"{tag}_nn"):
        body = _list_users(test_client, search=keyword)
        assert body["results"] == 0


def test_list_users_filter_by_activated(test_client):
    tag = _unique_tag()
    active = _create_user(test_client, f"{tag}On", "Smith", activated=True)
    inactive = _create_user(test_client, f"{tag}Off", "Smith", activated=False)

    body = _list_users(test_client, search=tag)
    assert set(_ids(body)) == {active, inactive}

    body = _list_users(test_client, search=tag, activated="true")
    assert _ids(body) == [active]
    assert body["users"][0]["activated"] is True

    body = _list_users(test_client, search=tag, activated="false")
    assert _ids(body) == [inactive]
    assert body["users"][0]["activated"] is False


def test_list_users_filter_by_activated_without_search(test_client):
    _create_user(test_client, f"{_unique_tag()}On", "Smith", activated=True)
    _create_user(test_client, f"{_unique_tag()}Off", "Smith", activated=False)

    active = _list_users(test_client, limit=100, activated="true")
    assert active["results"] >= 1
    assert all(u["activated"] is True for u in active["users"])

    inactive = _list_users(test_client, limit=100, activated="false")
    assert inactive["results"] >= 1
    assert all(u["activated"] is False for u in inactive["users"])


def test_list_users_search_and_activated_combined_no_match(test_client):
    tag = _unique_tag()
    _create_user(test_client, f"{tag}Off", "Smith", activated=False)

    body = _list_users(test_client, search=tag, activated="true")
    assert body["results"] == 0
    assert body["users"] == []


def test_list_users_pagination(test_client):
    tag = _unique_tag()
    created = {_create_user(test_client, f"{tag}User{i}", "Smith") for i in range(3)}

    full = _list_users(test_client, search=tag, limit=100)
    assert set(_ids(full)) == created

    page1 = _list_users(test_client, search=tag, limit=2, page=1)
    page2 = _list_users(test_client, search=tag, limit=2, page=2)
    page3 = _list_users(test_client, search=tag, limit=2, page=3)

    assert page1["results"] == 2
    assert page2["results"] == 1
    assert page3["results"] == 0
    assert not set(_ids(page1)) & set(_ids(page2))
    # Ordering is deterministic, so pages concatenate to the full ordered list.
    assert _ids(page1) + _ids(page2) == _ids(full)


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 1},
        {"limit": 100},
        {"page": 1},
        {"page": 999},
        {"search": "a" * 100},
    ],
)
def test_list_users_boundary_params_accepted(test_client, params):
    response = test_client.get("/api/users/", params=params)
    assert response.status_code == 200


@pytest.mark.parametrize(
    "params, field",
    [
        ({"page": 0}, "page"),
        ({"page": -1}, "page"),
        ({"page": "abc"}, "page"),
        ({"limit": 0}, "limit"),
        ({"limit": -5}, "limit"),
        ({"limit": 101}, "limit"),
        ({"limit": "abc"}, "limit"),
        ({"search": "a" * 101}, "search"),
        ({"activated": "notabool"}, "activated"),
    ],
)
def test_list_users_invalid_params_return_422(test_client, params, field):
    response = test_client.get("/api/users/", params=params)
    assert response.status_code == 422
    locs = [tuple(err["loc"]) for err in response.json()["detail"]]
    assert ("query", field) in locs
