from getpass import getpass
from werkzeug.security import generate_password_hash
from app import app
from database import get_db

if __name__ == "__main__":
    username = input("Nome de usuário: ").strip()
    password = getpass("Senha (mínimo de 12 caracteres): ")
    confirm = getpass("Confirme a senha: ")
    if not username or len(username)>50 or len(password)<12 or password != confirm:
        raise SystemExit("Dados inválidos, senha curta ou confirmação diferente.")
    with app.app_context():
        db = get_db()
        try:
            db.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                       (username, generate_password_hash(password, method="scrypt")))
            db.commit()
            print("Usuário criado com sucesso.")
        except Exception:
            db.rollback()
            raise SystemExit("Não foi possível criar. Verifique se o usuário já existe.")
