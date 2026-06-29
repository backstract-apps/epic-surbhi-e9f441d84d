from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AffiliateReferrals(BaseModel):
    referrer_id: int
    referred_id: Optional[Union[int, float]]=None
    commission_rate: Optional[float]=None
    created_at_dt: Optional[Any]=None


class ReadAffiliateReferrals(BaseModel):
    referrer_id: int
    referred_id: Optional[Union[int, float]]=None
    commission_rate: Optional[float]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Bets(BaseModel):
    user_id: int
    game_id: int
    bet_amount: float
    payout_amount: Optional[float]=None
    profit_amount: Optional[float]=None
    outcome: str
    game_details: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadBets(BaseModel):
    user_id: int
    game_id: int
    bet_amount: float
    payout_amount: Optional[float]=None
    profit_amount: Optional[float]=None
    outcome: str
    game_details: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class GameCategories(BaseModel):
    category_name: str
    slug: str
    created_at_dt: Optional[Any]=None


class ReadGameCategories(BaseModel):
    category_name: str
    slug: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Games(BaseModel):
    category_id: Optional[Union[int, float]]=None
    game_name: str
    provider_name: str
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadGames(BaseModel):
    category_id: Optional[Union[int, float]]=None
    game_name: str
    provider_name: str
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Transactions(BaseModel):
    user_id: int
    wallet_id: Optional[Union[int, float]]=None
    txn_type: str
    amount: float
    status: Optional[str]=None
    external_ref: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadTransactions(BaseModel):
    user_id: int
    wallet_id: Optional[Union[int, float]]=None
    txn_type: str
    amount: float
    status: Optional[str]=None
    external_ref: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Wallets(BaseModel):
    user_id: int
    balance: Optional[float]=None
    currency_code: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadWallets(BaseModel):
    user_id: int
    balance: Optional[float]=None
    currency_code: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostBets(BaseModel):
    user_id: Union[int, float] = Field(...)
    game_id: Union[int, float] = Field(...)
    bet_amount: Any = Field(...)
    payout_amount: Optional[Any]=None
    profit_amount: Optional[Any]=None
    outcome: str = Field(..., max_length=20)
    game_details: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutBetsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    game_id: Union[int, float] = Field(...)
    bet_amount: Any = Field(...)
    payout_amount: Optional[Any]=None
    profit_amount: Optional[Any]=None
    outcome: str = Field(..., max_length=20)
    game_details: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAffiliateReferrals(BaseModel):
    referrer_id: Union[int, float] = Field(...)
    referred_id: Optional[Union[int, float]]=None
    commission_rate: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAffiliateReferralsId(BaseModel):
    id: str = Field(..., max_length=100)
    referrer_id: Union[int, float] = Field(...)
    referred_id: Optional[Union[int, float]]=None
    commission_rate: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTransactions(BaseModel):
    user_id: Union[int, float] = Field(...)
    wallet_id: Optional[Union[int, float]]=None
    txn_type: str = Field(..., max_length=50)
    amount: Any = Field(...)
    status: Optional[str]=None
    external_ref: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTransactionsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    wallet_id: Optional[Union[int, float]]=None
    txn_type: str = Field(..., max_length=50)
    amount: Any = Field(...)
    status: Optional[str]=None
    external_ref: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGames(BaseModel):
    category_id: Optional[Union[int, float]]=None
    game_name: str = Field(..., max_length=100)
    provider_name: str = Field(..., max_length=100)
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGamesId(BaseModel):
    id: str = Field(..., max_length=100)
    category_id: Optional[Union[int, float]]=None
    game_name: str = Field(..., max_length=100)
    provider_name: str = Field(..., max_length=100)
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostWallets(BaseModel):
    user_id: Union[int, float] = Field(...)
    balance: Optional[Any]=None
    currency_code: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutWalletsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    balance: Optional[Any]=None
    currency_code: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGameCategories(BaseModel):
    category_name: str = Field(..., max_length=50)
    slug: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGameCategoriesId(BaseModel):
    id: str = Field(..., max_length=100)
    category_name: str = Field(..., max_length=50)
    slug: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetBetsIdQueryParams(BaseModel):
    """Query parameter validation for get_bets_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteBetsIdQueryParams(BaseModel):
    """Query parameter validation for delete_bets_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAffiliateReferralsIdQueryParams(BaseModel):
    """Query parameter validation for get_affiliate_referrals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAffiliateReferralsIdQueryParams(BaseModel):
    """Query parameter validation for delete_affiliate_referrals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTransactionsIdQueryParams(BaseModel):
    """Query parameter validation for get_transactions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGamesIdQueryParams(BaseModel):
    """Query parameter validation for get_games_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGamesIdQueryParams(BaseModel):
    """Query parameter validation for delete_games_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWalletsIdQueryParams(BaseModel):
    """Query parameter validation for get_wallets_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWalletsIdQueryParams(BaseModel):
    """Query parameter validation for delete_wallets_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGameCategoriesIdQueryParams(BaseModel):
    """Query parameter validation for get_game_categories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGameCategoriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_game_categories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTransactionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_transactions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
