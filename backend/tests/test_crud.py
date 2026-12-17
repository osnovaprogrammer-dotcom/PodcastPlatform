from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from backend import auth, crud, models
from backend.database import Session


def test_repository(client):
    with Session() as db:
        user = crud.add(db, models.User, username="anna", role="listener", password_hash="hash")
        assert crud.by_name(db, "anna") is user
        crud.update(db, user, username="elena")
        assert crud.listing(db, models.User, username="elena") == [user]
        crud.delete(db, user)
        assert not crud.listing(db, models.User)


def test_failed_transaction():
    db = Mock()
    db.commit.side_effect = IntegrityError("", {}, Exception())
    with pytest.raises(HTTPException) as error:
        crud.commit(db)
    assert error.value.status_code == 409
    db.rollback.assert_called_once()


@patch("backend.auth.crud.by_name", return_value=None)
def test_unknown_user(find):
    db = Mock()
    with pytest.raises(HTTPException) as error:
        auth.login(db, "unknown", "password")
    assert error.value.status_code == 401
    find.assert_called_once_with(db, "unknown")

