#!/usr/bin/env python3
"""
craft.py - CLI scaffolding tool for FastAPI + SQLModel projects.
https://github.com/Mroshan15200/fastapi-craft

Usage: python craft.py --help
"""

import os
import sys
import argparse


#  Pluralizer 

IRREGULARS = {
    "person": "people", "man": "men", "woman": "women", "child": "children",
    "tooth": "teeth", "foot": "feet", "mouse": "mice", "goose": "geese",
    "ox": "oxen", "leaf": "leaves", "life": "lives", "knife": "knives",
    "wife": "wives", "wolf": "wolves", "half": "halves", "self": "selves",
    "elf": "elves", "loaf": "loaves", "potato": "potatoes", "tomato": "tomatoes",
    "cactus": "cacti", "focus": "foci", "fungus": "fungi", "nucleus": "nuclei",
    "syllabus": "syllabi", "analysis": "analyses", "diagnosis": "diagnoses",
    "oasis": "oases", "thesis": "theses", "crisis": "crises",
    "criterion": "criteria", "phenomenon": "phenomena", "datum": "data",
    "medium": "media", "index": "indices", "matrix": "matrices",
    "vertex": "vertices", "quiz": "quizzes", "status": "statuses",
    "bus": "buses", "campus": "campuses", "virus": "viruses",
    "category": "categories", "query": "queries", "entry": "entries",
    "story": "stories", "library": "libraries", "property": "properties",
    "activity": "activities", "currency": "currencies", "country": "countries",
    "company": "companies", "city": "cities", "delivery": "deliveries",
    "reply": "replies", "policy": "policies", "diary": "diaries",
}


def pluralize(word: str) -> str:
    w = word.lower()
    if w in IRREGULARS:
        return IRREGULARS[w]
    invariants = {"sheep","deer","fish","series","species","aircraft","data",
                  "information","news","equipment","software","hardware",
                  "furniture","money","rice","water"}
    if w in invariants:
        return w
    rules = [
        (lambda s: s.endswith("quiz"),                                                    lambda s: s + "zes"),
        (lambda s: s.endswith("o") and len(s)>1 and s[-2] in "aeiou",                    lambda s: s + "s"),
        (lambda s: s.endswith("o") and len(s)>1 and s[-2] not in "aeiou",                lambda s: s + "es"),
        (lambda s: s.endswith("y") and len(s)>1 and s[-2] in "aeiou",                    lambda s: s + "s"),
        (lambda s: s.endswith("y") and len(s)>1 and s[-2] not in "aeiou",                lambda s: s[:-1] + "ies"),
        (lambda s: s.endswith(("s","x","z","sh","ch")),                                   lambda s: s + "es"),
        (lambda s: s.endswith("fe"),                                                      lambda s: s[:-2] + "ves"),
        (lambda s: s.endswith("f") and s not in {"roof","proof","belief","chef","chief"}, lambda s: s[:-1] + "ves"),
        (lambda s: True,                                                                  lambda s: s + "s"),
    ]
    for condition, transform in rules:
        if condition(w):
            return transform(w)
    return w + "s"


#  Templates 

def model_template(name: str, with_schemas: bool = True) -> str:
    lower = name.lower()
    table = pluralize(lower)

    schemas = f"""
#  Request / Response schemas 

class {name}Create({name}Base):
    pass


class {name}Update(SQLModel):
    pass  # TODO: add your updatable fields here (all Optional)


class {name}Response({name}Base):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
""" if with_schemas else ""

    return f"""\
from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from sqlalchemy import func
from sqlalchemy import DateTime as SADateTime, Column


#  Shared fields (used by Create / Update / Response) 

class {name}Base(SQLModel):
    pass  # TODO: add your shared fields here


#  Table model (the actual DB table) 

class {name}({name}Base, table=True):
    __tablename__ = "{table}"

    id: Optional[int] = Field(default=None, primary_key=True)
    # TODO: add your columns here

    created_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(SADateTime(timezone=True), server_default=func.now()),
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(SADateTime(timezone=True), onupdate=func.now()),
    )

    def __repr__(self) -> str:
        return f"<{name}(id={{self.id}})>"
{schemas}"""


def service_template(name: str) -> str:
    lower = name.lower()
    return f"""\
from typing import List
from sqlmodel import Session, select
from fastapi import HTTPException
from app.models.{lower} import {name}, {name}Create, {name}Update


class {name}Service:
    \"\"\"Business logic for {name}.\"\"\"

    def get(self, db: Session, {lower}_id: int) -> {name}:
        obj = db.get({name}, {lower}_id)
        if not obj:
            raise HTTPException(status_code=404, detail="{name} not found")
        return obj

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[{name}]:
        return db.exec(select({name}).offset(skip).limit(limit)).all()

    def create(self, db: Session, data: {name}Create) -> {name}:
        # TODO: add any pre-creation business logic here (e.g. uniqueness check)
        obj = {name}.model_validate(data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def update(self, db: Session, {lower}_id: int, data: {name}Update) -> {name}:
        obj = self.get(db, {lower}_id)  # raises 404 if not found
        # TODO: add any pre-update business logic here
        obj.sqlmodel_update(data.model_dump(exclude_unset=True))
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    def delete(self, db: Session, {lower}_id: int) -> None:
        obj = self.get(db, {lower}_id)  # raises 404 if not found
        # TODO: add any pre-delete business logic here (e.g. cascade checks)
        db.delete(obj)
        db.commit()


#  Singleton instance 

{lower}_service = {name}Service()
"""


def router_template(name: str) -> str:
    lower = name.lower()
    plural = pluralize(lower)
    return f"""\
from typing import List
from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.database import get_db
from app.models.{lower} import {name}Create, {name}Update, {name}Response
from app.services.{lower}_services import {lower}_service

router = APIRouter(prefix="/{plural}", tags=["{name}"])


@router.get("/", response_model=List[{name}Response])
def list_{plural}(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return {lower}_service.get_all(db, skip=skip, limit=limit)


@router.get("/{{id}}", response_model={name}Response)
def get_{lower}(id: int, db: Session = Depends(get_db)):
    return {lower}_service.get(db, id)


@router.post("/", response_model={name}Response, status_code=201)
def create_{lower}(data: {name}Create, db: Session = Depends(get_db)):
    return {lower}_service.create(db, data)


@router.put("/{{id}}", response_model={name}Response)
def update_{lower}(id: int, data: {name}Update, db: Session = Depends(get_db)):
    return {lower}_service.update(db, id, data)


@router.delete("/{{id}}", status_code=204)
def delete_{lower}(id: int, db: Session = Depends(get_db)):
    {lower}_service.delete(db, id)
"""


#  Standalone service templates 

def standalone_service_template(name: str, kind: str) -> str:
    lower = name.lower()

    if kind == "auth":
        return f"""\
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select
from app.database import get_db
# TODO: update this import to match your user model path
# from app.models.user import User

#  Config 

SECRET_KEY = "change-me"          # TODO: load from env
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


#  Password helpers 

def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


#  Token helpers 

def create_access_token(subject: str | int, expires_delta: Optional[timedelta] = None) -> str:
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return jwt.encode({{"sub": str(subject), "exp": expire}}, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(subject: str | int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    return jwt.encode({{"sub": str(subject), "exp": expire, "type": "refresh"}}, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


#  Auth logic 

# def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
#     user = db.exec(select(User).where(User.email == email)).first()
#     if not user or not verify_password(password, user.password):
#         return None
#     return user


#  Current user dependency 

# Uncomment and update the User import above before using this.
#
# def get_current_user(
#     token: str = Depends(oauth2_scheme),
#     db: Session = Depends(get_db),
# ) -> User:
#     user_id = decode_token(token)
#     if not user_id:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Invalid or expired token",
#             headers={{"WWW-Authenticate": "Bearer"}},
#         )
#     user = db.get(User, int(user_id))
#     if not user:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="User no longer exists",
#             headers={{"WWW-Authenticate": "Bearer"}},
#         )
#     return user


#  Usage in a protected router 

# from app.services.auth_service import get_current_user
#
# @router.get("/me")
# def get_me(current_user: User = Depends(get_current_user)):
#     return current_user
#
# @router.delete("/{id}")
# def delete_item(id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
#     ...
"""

    if kind == "ml":
        return f"""\
from typing import Any
import numpy as np
# TODO: import your model library (e.g. torch, tensorflow, sklearn, etc.)


#  Model lifecycle 

class {name}Service:
    \"\"\"Wraps a ML model with load / predict / health logic.\"\"\"

    def __init__(self) -> None:
        self.model: Any = None
        self.is_loaded: bool = False

    def load(self, model_path: str) -> None:
        \"\"\"Load model from disk. Replace with your actual loader.\"\"\"
        # TODO: e.g. self.model = torch.load(model_path)
        #             self.model = joblib.load(model_path)
        self.is_loaded = True
        print(f"[{name}Service] model loaded from {{model_path}}")

    def predict(self, inputs: list[Any]) -> list[Any]:
        \"\"\"Run inference and return predictions.\"\"\"
        if not self.is_loaded:
            raise RuntimeError("Model is not loaded. Call load() first.")
        # TODO: preprocess → model(inputs) → postprocess
        arr = np.array(inputs)
        return arr.tolist()

    def health(self) -> dict:
        return {{"status": "ok" if self.is_loaded else "not_loaded"}}


#  Singleton instance 

{lower}_service = {name}Service()
"""

    # Generic / default 
    return f"""\
from typing import Any


class {name}Service:
    \"\"\"
    {name} service.
    Add your business logic, external API calls, or utility methods here.
    \"\"\"

    def __init__(self) -> None:
        pass  # TODO: inject config, clients, or dependencies here

    def run(self, *args: Any, **kwargs: Any) -> Any:
        \"\"\"Main entry point for {name} logic.\"\"\"
        # TODO: implement
        raise NotImplementedError


# ── Singleton instance 

{lower}_service = {name}Service()
"""


# File writer 

def write_file(path: str, content: str, overwrite: bool = False) -> str:
    if os.path.exists(path) and not overwrite:
        return f"  \033[33mSKIPPED\033[0m  {path}  (already exists)"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    status = "UPDATED " if overwrite else "CREATED "
    return f"  \033[32m{status}\033[0m {path}"


# Commands

def cmd_make_model(name: str, force: bool = False, no_schemas: bool = False):
    lower = name.lower()
    path = f"app/models/{lower}.py"
    content = model_template(name, with_schemas=not no_schemas)

    print(f"\n\033[1mCreating model \033[36m{name}\033[0m\033[1m...\033[0m\n")
    print(write_file(path, content, overwrite=force))
    print(f"\n\033[1m✓ Done!\033[0m\n")
    print(f"  \033[90mImport it with:\033[0m")
    print(f"  \033[90m  from app.models.{lower} import {name}\033[0m\n")


def cmd_make_crud(name: str, force: bool = False, no_router: bool = False):
    lower = name.lower()
    plural = pluralize(lower)

    files = [
        (f"app/models/{lower}.py",            model_template(name, with_schemas=True)),
        (f"app/services/{lower}_services.py", service_template(name)),
    ]
    if not no_router:
        files.append((f"app/routers/{lower}_router.py", router_template(name)))

    print(f"\n\033[1mScaffolding CRUD for \033[36m{name}\033[0m\033[1m...\033[0m\n")
    for path, content in files:
        print(write_file(path, content, overwrite=force))

    print(f"\n\033[1m✓ Done!\033[0m  {len(files)} file(s) processed.\n")
    if not no_router:
        print(f"  \033[90mTip: register the router in main.py:\033[0m")
        print(f"  \033[90m  from app.routers.{lower}_router import router as {plural}_router\033[0m")
        print(f"  \033[90m  app.include_router({plural}_router)\033[0m\n")


def cmd_make_service(name: str, kind: str = "generic", force: bool = False):
    lower = name.lower()
    path = f"app/services/{lower}_service.py"
    content = standalone_service_template(name, kind)

    label = f"[{kind}]" if kind != "generic" else ""
    print(f"\n\033[1mCreating {label} service \033[36m{name}Service\033[0m\033[1m...\033[0m\n")
    print(write_file(path, content, overwrite=force))
    print(f"\n\033[1m✓ Done!\033[0m\n")
    print(f"  \033[90mImport it with:\033[0m")
    print(f"  \033[90m  from app.services.{lower}_service import {lower}_service\033[0m\n")


#  CLI entry point

COMMANDS = {
    "make:model":   "Generate a model file only  (--no-schemas to skip request/response classes)",
    "make:crud":    "Generate model + schemas, service, and router files",
    "make:service": "Generate a standalone service file  (--type auth|ml|generic)",
}


def print_help():
    print("\n\033[1mcraft\033[0m — Scaffolding CLI (FastAPI + SQLModel)\n")
    print("Usage:  craft <command> <Name> [options]\n")
    print("Available commands:")
    for cmd, desc in COMMANDS.items():
        print(f"  \033[36m{cmd:<20}\033[0m {desc}")
    print("\nOptions:")
    print("  --force          Overwrite existing files")
    print("  --no-schemas     Skip Create/Update/Response schemas  (make:model only)")
    print("  --no-router      Skip router file generation          (make:crud only)")
    print("  --type           Service type: auth | ml | generic    (make:service only)")
    print("\nExamples:")
    print("  craft make:model Product")
    print("  craft make:model Tag --no-schemas")
    print("  craft make:crud User")
    print("  craft make:crud Order --no-router")
    print("  craft make:service Auth --type auth")
    print("  craft make:service Recommender --type ml")
    print("  craft make:service Email\n")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print_help()
        sys.exit(0)

    command = sys.argv[1]
    if command not in COMMANDS:
        print(f"\n\033[31mError:\033[0m Unknown command '{command}'")
        print_help()
        sys.exit(1)

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("command")
    parser.add_argument("name", help="Name in PascalCase, e.g. User")
    parser.add_argument("--force",      action="store_true")
    parser.add_argument("--no-schemas", action="store_true")
    parser.add_argument("--no-router",  action="store_true")
    parser.add_argument("--type", dest="kind", default="generic",
                        choices=["auth", "ml", "generic"],
                        help="Service type (make:service only)")
    args = parser.parse_args()

    name = args.name[0].upper() + args.name[1:]

    if args.command == "make:model":
        cmd_make_model(name, force=args.force, no_schemas=args.no_schemas)
    elif args.command == "make:crud":
        cmd_make_crud(name, force=args.force, no_router=args.no_router)
    elif args.command == "make:service":
        cmd_make_service(name, kind=args.kind, force=args.force)


if __name__ == "__main__":
    main()