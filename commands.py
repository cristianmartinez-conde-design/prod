import click
from flask.cli import with_appcontext
from .utils.seed_users import create_test_users

def init_app(app):
    app.cli.add_command(seed_users_command)

@click.command('seed-users')
@with_appcontext
def seed_users_command():
    """Crear usuarios de prueba"""
    click.echo('Creando usuarios de prueba...')
    users = create_test_users()
    click.echo(f'Se crearon {len(users)} usuarios de prueba') 