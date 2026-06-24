# se231114 sabahat arshad

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import get_db
from auth import get_current_user, create_access_token, verify_password, get_password_hash
from models import User, Grade
from schemas import UserCreate, UserResponse, Token, ItemCreate, ItemResponse

app = FastAPI(title="Student Grade Management System")

ROLL_NUMBER = "SE231114"
LAST4 = "1114"  # last 4 digits required in usernames


def _validate_username_format(username: str) -> str:
    uname = username.lower()
    if LAST4 not in uname:
        raise HTTPException(
            status_code=400,
            detail=f"Username must contain the last 4 digits of your roll number: {LAST4}."
        )
    if uname.startswith("admin_"):
        return "admin"
    if uname.startswith("user_"):
        return "user"
    raise HTTPException(
        status_code=400,
        detail="Username must follow the required format: admin_<last4>... or user_<last4>..."
    )


# ---------------------------- AUTH ENDPOINTS ----------------------------

@app.post("/auth/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(
        (User.username == user.username) | (User.email == user.email)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists.")

    role = _validate_username_format(user.username)
    hashed_pwd = get_password_hash(user.password)

    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_pwd,
        full_name=user.full_name,
        role=role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/auth/token", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid username or password.")

    access_token = create_access_token({"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/auth/profile", response_model=UserResponse)
def profile(current_user: User = Depends(get_current_user)):
    return current_user


# ---------------------------- CRUD ENDPOINTS ----------------------------

@app.post("/api/items/", response_model=ItemResponse, status_code=201)
def create_item(
    item: ItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    new_item = Grade(**item.model_dump(), owner_id=current_user.id)
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item


@app.get("/api/items/", response_model=list[ItemResponse])
def list_items(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Grade)
    if current_user.role != "admin":
        query = query.filter(Grade.owner_id == current_user.id)
    return query.offset(skip).limit(limit).all()


@app.get("/api/items/{item_id}", response_model=ItemResponse)
def get_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.query(Grade).filter(Grade.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found.")

    if current_user.role != "admin" and item.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this item.")

    return item


@app.patch("/api/items/{item_id}", response_model=ItemResponse)
def update_item(
    item_id: int,
    item: ItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(Grade).filter(Grade.id == item_id).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Item not found.")

    if current_user.role != "admin" and existing.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this item.")

    for field, value in item.model_dump().items():
        setattr(existing, field, value)

    db.commit()
    db.refresh(existing)
    return existing


@app.delete("/api/items/{item_id}")
def delete_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(Grade).filter(Grade.id == item_id).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Item not found.")

    if current_user.role != "admin" and existing.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this item.")

    db.delete(existing)
    db.commit()
    return {"message": "Item deleted successfully"}
