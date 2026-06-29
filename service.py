from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_bets(
    request: Request,
    db: Session,
):

    query = db.query(models.Bets)

    bets_all = query.all()
    bets_all = [new_data.to_dict() for new_data in bets_all] if bets_all else bets_all

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bets_all": bets_all},
    }
    return res


async def get_bets_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Bets)
    query = query.filter(and_(models.Bets.id == id))

    bets_one = query.first()

    bets_one = (
        (bets_one.to_dict() if hasattr(bets_one, "to_dict") else vars(bets_one))
        if bets_one
        else bets_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bets_one": bets_one},
    }
    return res


async def post_bets(
    request: Request,
    db: Session,
    raw_data: schemas.PostBets,
):
    user_id: Union[int, float] = raw_data.user_id
    game_id: Union[int, float] = raw_data.game_id
    bet_amount: float = raw_data.bet_amount
    payout_amount: float = raw_data.payout_amount
    profit_amount: float = raw_data.profit_amount
    outcome: str = raw_data.outcome
    game_details: str = raw_data.game_details
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "game_id": game_id,
        "outcome": outcome,
        "user_id": user_id,
        "bet_amount": bet_amount,
        "game_details": game_details,
        "created_at_dt": created_at_dt,
        "payout_amount": payout_amount,
        "profit_amount": profit_amount,
    }
    new_bets = models.Bets(**record_to_be_added)
    db.add(new_bets)
    db.commit()
    db.refresh(new_bets)
    bets_inserted_record = new_bets.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bets_inserted_record": bets_inserted_record},
    }
    return res


async def put_bets_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutBetsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    game_id: Union[int, float] = raw_data.game_id
    bet_amount: float = raw_data.bet_amount
    payout_amount: float = raw_data.payout_amount
    profit_amount: float = raw_data.profit_amount
    outcome: str = raw_data.outcome
    game_details: str = raw_data.game_details
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Bets)
    query = query.filter(and_(models.Bets.id == id))
    bets_edited_record = query.first()

    if bets_edited_record:
        for key, value in {
            "id": id,
            "game_id": game_id,
            "outcome": outcome,
            "user_id": user_id,
            "bet_amount": bet_amount,
            "game_details": game_details,
            "created_at_dt": created_at_dt,
            "payout_amount": payout_amount,
            "profit_amount": profit_amount,
        }.items():
            setattr(bets_edited_record, key, value)

        db.commit()

        db.refresh(bets_edited_record)

        bets_edited_record = (
            bets_edited_record.to_dict()
            if hasattr(bets_edited_record, "to_dict")
            else vars(bets_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bets_edited_record": bets_edited_record},
    }
    return res


async def delete_bets_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Bets)
    query = query.filter(and_(models.Bets.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        bets_deleted = record_to_delete.to_dict()
    else:
        bets_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bets_deleted": bets_deleted},
    }
    return res


async def get_affiliate_referrals(
    request: Request,
    db: Session,
):

    query = db.query(models.AffiliateReferrals)

    affiliate_referrals_all = query.all()
    affiliate_referrals_all = (
        [new_data.to_dict() for new_data in affiliate_referrals_all]
        if affiliate_referrals_all
        else affiliate_referrals_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"affiliate_referrals_all": affiliate_referrals_all},
    }
    return res


async def get_affiliate_referrals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AffiliateReferrals)
    query = query.filter(and_(models.AffiliateReferrals.id == id))

    affiliate_referrals_one = query.first()

    affiliate_referrals_one = (
        (
            affiliate_referrals_one.to_dict()
            if hasattr(affiliate_referrals_one, "to_dict")
            else vars(affiliate_referrals_one)
        )
        if affiliate_referrals_one
        else affiliate_referrals_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"affiliate_referrals_one": affiliate_referrals_one},
    }
    return res


async def post_affiliate_referrals(
    request: Request,
    db: Session,
    raw_data: schemas.PostAffiliateReferrals,
):
    referrer_id: Union[int, float] = raw_data.referrer_id
    referred_id: Union[int, float] = raw_data.referred_id
    commission_rate: float = raw_data.commission_rate
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "referred_id": referred_id,
        "referrer_id": referrer_id,
        "created_at_dt": created_at_dt,
        "commission_rate": commission_rate,
    }
    new_affiliate_referrals = models.AffiliateReferrals(**record_to_be_added)
    db.add(new_affiliate_referrals)
    db.commit()
    db.refresh(new_affiliate_referrals)
    affiliate_referrals_inserted_record = new_affiliate_referrals.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "affiliate_referrals_inserted_record": affiliate_referrals_inserted_record
        },
    }
    return res


async def put_affiliate_referrals_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAffiliateReferralsId,
):
    id: str = raw_data.id
    referrer_id: Union[int, float] = raw_data.referrer_id
    referred_id: Union[int, float] = raw_data.referred_id
    commission_rate: float = raw_data.commission_rate
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AffiliateReferrals)
    query = query.filter(and_(models.AffiliateReferrals.id == id))
    affiliate_referrals_edited_record = query.first()

    if affiliate_referrals_edited_record:
        for key, value in {
            "id": id,
            "referred_id": referred_id,
            "referrer_id": referrer_id,
            "created_at_dt": created_at_dt,
            "commission_rate": commission_rate,
        }.items():
            setattr(affiliate_referrals_edited_record, key, value)

        db.commit()

        db.refresh(affiliate_referrals_edited_record)

        affiliate_referrals_edited_record = (
            affiliate_referrals_edited_record.to_dict()
            if hasattr(affiliate_referrals_edited_record, "to_dict")
            else vars(affiliate_referrals_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "affiliate_referrals_edited_record": affiliate_referrals_edited_record
        },
    }
    return res


async def delete_affiliate_referrals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AffiliateReferrals)
    query = query.filter(and_(models.AffiliateReferrals.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        affiliate_referrals_deleted = record_to_delete.to_dict()
    else:
        affiliate_referrals_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"affiliate_referrals_deleted": affiliate_referrals_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_transactions(
    request: Request,
    db: Session,
):

    query = db.query(models.Transactions)

    transactions_all = query.all()
    transactions_all = (
        [new_data.to_dict() for new_data in transactions_all]
        if transactions_all
        else transactions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"transactions_all": transactions_all},
    }
    return res


async def get_transactions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Transactions)
    query = query.filter(and_(models.Transactions.id == id))

    transactions_one = query.first()

    transactions_one = (
        (
            transactions_one.to_dict()
            if hasattr(transactions_one, "to_dict")
            else vars(transactions_one)
        )
        if transactions_one
        else transactions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"transactions_one": transactions_one},
    }
    return res


async def post_transactions(
    request: Request,
    db: Session,
    raw_data: schemas.PostTransactions,
):
    user_id: Union[int, float] = raw_data.user_id
    wallet_id: Union[int, float] = raw_data.wallet_id
    txn_type: str = raw_data.txn_type
    amount: float = raw_data.amount
    status: str = raw_data.status
    external_ref: str = raw_data.external_ref
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "amount": amount,
        "status": status,
        "user_id": user_id,
        "txn_type": txn_type,
        "wallet_id": wallet_id,
        "external_ref": external_ref,
        "created_at_dt": created_at_dt,
    }
    new_transactions = models.Transactions(**record_to_be_added)
    db.add(new_transactions)
    db.commit()
    db.refresh(new_transactions)
    transactions_inserted_record = new_transactions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"transactions_inserted_record": transactions_inserted_record},
    }
    return res


async def put_transactions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTransactionsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    wallet_id: Union[int, float] = raw_data.wallet_id
    txn_type: str = raw_data.txn_type
    amount: float = raw_data.amount
    status: str = raw_data.status
    external_ref: str = raw_data.external_ref
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Transactions)
    query = query.filter(and_(models.Transactions.id == id))
    transactions_edited_record = query.first()

    if transactions_edited_record:
        for key, value in {
            "id": id,
            "amount": amount,
            "status": status,
            "user_id": user_id,
            "txn_type": txn_type,
            "wallet_id": wallet_id,
            "external_ref": external_ref,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(transactions_edited_record, key, value)

        db.commit()

        db.refresh(transactions_edited_record)

        transactions_edited_record = (
            transactions_edited_record.to_dict()
            if hasattr(transactions_edited_record, "to_dict")
            else vars(transactions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"transactions_edited_record": transactions_edited_record},
    }
    return res


async def get_games(
    request: Request,
    db: Session,
):

    query = db.query(models.Games)

    games_all = query.all()
    games_all = (
        [new_data.to_dict() for new_data in games_all] if games_all else games_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_all": games_all},
    }
    return res


async def get_games_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Games)
    query = query.filter(and_(models.Games.id == id))

    games_one = query.first()

    games_one = (
        (games_one.to_dict() if hasattr(games_one, "to_dict") else vars(games_one))
        if games_one
        else games_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_one": games_one},
    }
    return res


async def post_games(
    request: Request,
    db: Session,
    raw_data: schemas.PostGames,
):
    category_id: Union[int, float] = raw_data.category_id
    game_name: str = raw_data.game_name
    provider_name: str = raw_data.provider_name
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "game_name": game_name,
        "is_active": is_active,
        "category_id": category_id,
        "created_at_dt": created_at_dt,
        "provider_name": provider_name,
        "updated_at_dt": updated_at_dt,
    }
    new_games = models.Games(**record_to_be_added)
    db.add(new_games)
    db.commit()
    db.refresh(new_games)
    games_inserted_record = new_games.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_inserted_record": games_inserted_record},
    }
    return res


async def put_games_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGamesId,
):
    id: str = raw_data.id
    category_id: Union[int, float] = raw_data.category_id
    game_name: str = raw_data.game_name
    provider_name: str = raw_data.provider_name
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Games)
    query = query.filter(and_(models.Games.id == id))
    games_edited_record = query.first()

    if games_edited_record:
        for key, value in {
            "id": id,
            "game_name": game_name,
            "is_active": is_active,
            "category_id": category_id,
            "created_at_dt": created_at_dt,
            "provider_name": provider_name,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(games_edited_record, key, value)

        db.commit()

        db.refresh(games_edited_record)

        games_edited_record = (
            games_edited_record.to_dict()
            if hasattr(games_edited_record, "to_dict")
            else vars(games_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_edited_record": games_edited_record},
    }
    return res


async def delete_games_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Games)
    query = query.filter(and_(models.Games.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        games_deleted = record_to_delete.to_dict()
    else:
        games_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"games_deleted": games_deleted},
    }
    return res


async def get_wallets(
    request: Request,
    db: Session,
):

    query = db.query(models.Wallets)

    wallets_all = query.all()
    wallets_all = (
        [new_data.to_dict() for new_data in wallets_all] if wallets_all else wallets_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"wallets_all": wallets_all},
    }
    return res


async def get_wallets_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Wallets)
    query = query.filter(and_(models.Wallets.id == id))

    wallets_one = query.first()

    wallets_one = (
        (
            wallets_one.to_dict()
            if hasattr(wallets_one, "to_dict")
            else vars(wallets_one)
        )
        if wallets_one
        else wallets_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"wallets_one": wallets_one},
    }
    return res


async def post_wallets(
    request: Request,
    db: Session,
    raw_data: schemas.PostWallets,
):
    user_id: Union[int, float] = raw_data.user_id
    balance: float = raw_data.balance
    currency_code: str = raw_data.currency_code
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "balance": balance,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "currency_code": currency_code,
        "updated_at_dt": updated_at_dt,
    }
    new_wallets = models.Wallets(**record_to_be_added)
    db.add(new_wallets)
    db.commit()
    db.refresh(new_wallets)
    wallets_inserted_record = new_wallets.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"wallets_inserted_record": wallets_inserted_record},
    }
    return res


async def put_wallets_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWalletsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    balance: float = raw_data.balance
    currency_code: str = raw_data.currency_code
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Wallets)
    query = query.filter(and_(models.Wallets.id == id))
    wallets_edited_record = query.first()

    if wallets_edited_record:
        for key, value in {
            "id": id,
            "balance": balance,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "currency_code": currency_code,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(wallets_edited_record, key, value)

        db.commit()

        db.refresh(wallets_edited_record)

        wallets_edited_record = (
            wallets_edited_record.to_dict()
            if hasattr(wallets_edited_record, "to_dict")
            else vars(wallets_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"wallets_edited_record": wallets_edited_record},
    }
    return res


async def delete_wallets_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Wallets)
    query = query.filter(and_(models.Wallets.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        wallets_deleted = record_to_delete.to_dict()
    else:
        wallets_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"wallets_deleted": wallets_deleted},
    }
    return res


async def get_game_categories(
    request: Request,
    db: Session,
):

    query = db.query(models.GameCategories)

    game_categories_all = query.all()
    game_categories_all = (
        [new_data.to_dict() for new_data in game_categories_all]
        if game_categories_all
        else game_categories_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_categories_all": game_categories_all},
    }
    return res


async def get_game_categories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GameCategories)
    query = query.filter(and_(models.GameCategories.id == id))

    game_categories_one = query.first()

    game_categories_one = (
        (
            game_categories_one.to_dict()
            if hasattr(game_categories_one, "to_dict")
            else vars(game_categories_one)
        )
        if game_categories_one
        else game_categories_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_categories_one": game_categories_one},
    }
    return res


async def post_game_categories(
    request: Request,
    db: Session,
    raw_data: schemas.PostGameCategories,
):
    category_name: str = raw_data.category_name
    slug: str = raw_data.slug
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "slug": slug,
        "category_name": category_name,
        "created_at_dt": created_at_dt,
    }
    new_game_categories = models.GameCategories(**record_to_be_added)
    db.add(new_game_categories)
    db.commit()
    db.refresh(new_game_categories)
    game_categories_inserted_record = new_game_categories.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_categories_inserted_record": game_categories_inserted_record},
    }
    return res


async def put_game_categories_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGameCategoriesId,
):
    id: str = raw_data.id
    category_name: str = raw_data.category_name
    slug: str = raw_data.slug
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.GameCategories)
    query = query.filter(and_(models.GameCategories.id == id))
    game_categories_edited_record = query.first()

    if game_categories_edited_record:
        for key, value in {
            "id": id,
            "slug": slug,
            "category_name": category_name,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(game_categories_edited_record, key, value)

        db.commit()

        db.refresh(game_categories_edited_record)

        game_categories_edited_record = (
            game_categories_edited_record.to_dict()
            if hasattr(game_categories_edited_record, "to_dict")
            else vars(game_categories_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_categories_edited_record": game_categories_edited_record},
    }
    return res


async def delete_game_categories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GameCategories)
    query = query.filter(and_(models.GameCategories.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        game_categories_deleted = record_to_delete.to_dict()
    else:
        game_categories_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_categories_deleted": game_categories_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """Xd3C_1CYuLRG6Z-_DTSqMB_y4kjwH6fzVdypFipuExY=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def delete_transactions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Transactions)
    query = query.filter(and_(models.Transactions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        transactions_deleted = record_to_delete.to_dict()
    else:
        transactions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"transactions_deleted": transactions_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJrZXNoYXYuc2hhcm1hQG5vdm9zdGFjay5jb20iLCAidXNlcl9pZCI6ICI0NGFjNTA2NmRiODE0ZWZjYmI2ZDJlZDY1ZDRiYjk2OCIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICI0NGFjNTA2NmRiODE0ZWZjYmI2ZDJlZDY1ZDRiYjk2OCIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MzM3NTEzNywgImV4cGlyeV90aW1lIjogMTc4MzM3NTEzN30yqVya3-2-8Jg0zIPTCZ28ONSu3e-yonvyZUDZe4rQFTQSf6XapCCJERKIFm3UCrxAyCnMCX_aqgRp5NVWrbAM",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_65ef4f87ced4402c9334dcb3cd00e4a3",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Xd3C_1CYuLRG6Z-_DTSqMB_y4kjwH6fzVdypFipuExY="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Xd3C_1CYuLRG6Z-_DTSqMB_y4kjwH6fzVdypFipuExY="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
