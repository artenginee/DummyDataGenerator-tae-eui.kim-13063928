from enum import Enum


class OrderStatus(str, Enum):
    """POC1/POC2와 동일한 대문자 값 사용"""
    RESERVED  = "RESERVED"
    REJECTED  = "REJECTED"
    PRODUCING = "PRODUCING"
    CONFIRMED = "CONFIRMED"
    RELEASE   = "RELEASE"


class JobStatus(str, Enum):
    """POC2 production_jobs.status 컬럼과 동일"""
    WAITING     = "WAITING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED   = "COMPLETED"
