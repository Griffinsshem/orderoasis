"""
Admin commands for the live database. Run from the backend directory, for example:

    DATABASE_URL='<your connection string>' FLASK_ENV=production \\
    SECRET_KEY=x JWT_SECRET_KEY=x flask --app wsgi users list

Passwords are typed at a hidden prompt, never passed on the command line, so they
do not end up in shell history.
"""
import click
from flask import Flask
from flask.cli import AppGroup

from app.extensions import db
from app.models.user import User
from app.utils.security import is_strong_password

users_cli = AppGroup("users", help="Manage user accounts.")


def _get_user(email: str) -> User:
    user = User.query.filter_by(email=email.strip().lower()).first()
    if user is None:
        raise click.ClickException(f"No user with email {email!r}.")
    return user


@users_cli.command("list")
def list_users():
    """List all accounts with their role and state."""
    for u in User.query.order_by(User.created_at).all():
        state = "deleted" if u.deleted_at else ("active" if u.is_active else "disabled")
        click.echo(f"{u.email:40} {u.role.value:18} {state}")


@users_cli.command("set-password")
@click.argument("email")
def set_password(email: str):
    """Set a new password for EMAIL (prompted twice, hidden)."""
    user = _get_user(email)
    password = click.prompt("New password", hide_input=True, confirmation_prompt=True)
    if not is_strong_password(password):
        raise click.ClickException(
            "Password too weak: need 12+ characters with upper, lower, a digit and a symbol."
        )
    user.set_password(password)
    user.reset_failed_logins()
    db.session.commit()
    click.echo(f"Password updated for {user.email}.")


@users_cli.command("disable")
@click.argument("email")
def disable(email: str):
    """Soft-delete EMAIL: the account can no longer log in."""
    user = _get_user(email)
    if user.deleted_at:
        click.echo(f"{user.email} is already disabled.")
        return
    user.soft_delete()
    db.session.commit()
    click.echo(f"Disabled {user.email}.")


def register_cli(app: Flask) -> None:
    app.cli.add_command(users_cli)
