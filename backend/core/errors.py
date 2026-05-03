from enum import Enum


class ErrorCode(Enum):
    SUCCESS = 0
    
    VALIDATION_ERROR = 1001
    MISSING_REQUIRED_FIELD = 1002
    INVALID_FORMAT = 1003
    
    AUTHENTICATION_FAILED = 2001
    TOKEN_EXPIRED = 2002
    INVALID_CREDENTIALS = 2003
    ACCOUNT_DISABLED = 2004
    
    PERMISSION_DENIED = 3001
    INSUFFICIENT_PRIVILEGES = 3002
    RESOURCE_ACCESS_DENIED = 3003
    
    RESOURCE_NOT_FOUND = 4001
    VEHICLE_NOT_FOUND = 4002
    USER_NOT_FOUND = 4003
    EVENT_NOT_FOUND = 4004
    ORDER_NOT_FOUND = 4005
    ALERT_NOT_FOUND = 4006
    
    CONFLICT_ERROR = 5001
    DUPLICATE_REGISTRATION = 5002
    EVENT_ALREADY_REGISTERED = 5003
    ORDER_ALREADY_ACCEPTED = 5004
    RESOURCE_ALREADY_EXISTS = 5005
    
    BUSINESS_ERROR = 6001
    INSUFFICIENT_CREDIT_SCORE = 6002
    EVENT_REGISTRATION_CLOSED = 6003
    EVENT_FULL = 6004
    INVALID_OPERATION = 6005
    ORDER_STATUS_INVALID = 6006
    EVENT_CANCEL_NOT_ALLOWED = 6007
    
    CONCURRENCY_ERROR = 7001
    RESOURCE_LOCKED = 7002
    VERSION_CONFLICT = 7003
    OVERSOLD_ERROR = 7004
    
    EXTERNAL_SERVICE_ERROR = 8001
    PAYMENT_FAILED = 8002
    NOTIFICATION_FAILED = 8003
    GEOCODING_FAILED = 8004
    
    SYSTEM_ERROR = 9001
    DATABASE_ERROR = 9002
    NETWORK_ERROR = 9003
    UNEXPECTED_ERROR = 9004


class ErrorMessage:
    MESSAGES = {
        ErrorCode.SUCCESS: "操作成功",
        
        ErrorCode.VALIDATION_ERROR: "数据验证失败",
        ErrorCode.MISSING_REQUIRED_FIELD: "缺少必填字段: {field}",
        ErrorCode.INVALID_FORMAT: "字段格式无效: {field}",
        
        ErrorCode.AUTHENTICATION_FAILED: "认证失败",
        ErrorCode.TOKEN_EXPIRED: "Token已过期",
        ErrorCode.INVALID_CREDENTIALS: "用户名或密码错误",
        ErrorCode.ACCOUNT_DISABLED: "账户已被禁用",
        
        ErrorCode.PERMISSION_DENIED: "权限不足",
        ErrorCode.INSUFFICIENT_PRIVILEGES: "权限等级不足",
        ErrorCode.RESOURCE_ACCESS_DENIED: "无权访问该资源",
        
        ErrorCode.RESOURCE_NOT_FOUND: "资源不存在",
        ErrorCode.VEHICLE_NOT_FOUND: "车辆不存在",
        ErrorCode.USER_NOT_FOUND: "用户不存在",
        ErrorCode.EVENT_NOT_FOUND: "活动不存在",
        ErrorCode.ORDER_NOT_FOUND: "订单不存在",
        ErrorCode.ALERT_NOT_FOUND: "警报不存在",
        
        ErrorCode.CONFLICT_ERROR: "资源冲突",
        ErrorCode.DUPLICATE_REGISTRATION: "重复注册",
        ErrorCode.EVENT_ALREADY_REGISTERED: "您已报名该活动",
        ErrorCode.ORDER_ALREADY_ACCEPTED: "该订单已被接单",
        ErrorCode.RESOURCE_ALREADY_EXISTS: "资源已存在",
        
        ErrorCode.BUSINESS_ERROR: "业务逻辑错误",
        ErrorCode.INSUFFICIENT_CREDIT_SCORE: "信用分不足，需要至少 {required} 分",
        ErrorCode.EVENT_REGISTRATION_CLOSED: "活动报名已结束",
        ErrorCode.EVENT_FULL: "活动名额已满",
        ErrorCode.INVALID_OPERATION: "无效操作",
        ErrorCode.ORDER_STATUS_INVALID: "订单状态不允许该操作",
        ErrorCode.EVENT_CANCEL_NOT_ALLOWED: "无法取消该报名",
        
        ErrorCode.CONCURRENCY_ERROR: "并发冲突",
        ErrorCode.RESOURCE_LOCKED: "资源被锁定",
        ErrorCode.VERSION_CONFLICT: "版本冲突",
        ErrorCode.OVERSOLD_ERROR: "库存不足",
        
        ErrorCode.EXTERNAL_SERVICE_ERROR: "外部服务错误",
        ErrorCode.PAYMENT_FAILED: "支付失败",
        ErrorCode.NOTIFICATION_FAILED: "通知发送失败",
        ErrorCode.GEOCODING_FAILED: "地址解析失败",
        
        ErrorCode.SYSTEM_ERROR: "系统错误",
        ErrorCode.DATABASE_ERROR: "数据库操作失败",
        ErrorCode.NETWORK_ERROR: "网络错误",
        ErrorCode.UNEXPECTED_ERROR: "发生意外错误",
    }
    
    @classmethod
    def get_message(cls, error_code, **kwargs):
        message = cls.MESSAGES.get(error_code, "未知错误")
        try:
            return message.format(**kwargs)
        except (KeyError, IndexError):
            return message


class PlatformException(Exception):
    def __init__(self, error_code, message=None, **kwargs):
        self.error_code = error_code
        self.kwargs = kwargs
        self._message = message or ErrorMessage.get_message(error_code, **kwargs)
        super().__init__(self._message)
    
    @property
    def message(self):
        return self._message
    
    @property
    def code(self):
        return self.error_code.value
    
    def to_dict(self):
        return {
            'code': self.code,
            'message': self.message,
            'error': self.error_code.name
        }


class ValidationException(PlatformException):
    def __init__(self, message=None, **kwargs):
        super().__init__(ErrorCode.VALIDATION_ERROR, message, **kwargs)


class AuthException(PlatformException):
    def __init__(self, error_code=ErrorCode.AUTHENTICATION_FAILED, message=None, **kwargs):
        super().__init__(error_code, message, **kwargs)


class PermissionException(PlatformException):
    def __init__(self, error_code=ErrorCode.PERMISSION_DENIED, message=None, **kwargs):
        super().__init__(error_code, message, **kwargs)


class NotFoundException(PlatformException):
    def __init__(self, error_code=ErrorCode.RESOURCE_NOT_FOUND, message=None, **kwargs):
        super().__init__(error_code, message, **kwargs)


class BusinessException(PlatformException):
    def __init__(self, error_code=ErrorCode.BUSINESS_ERROR, message=None, **kwargs):
        super().__init__(error_code, message, **kwargs)


class ConcurrencyException(PlatformException):
    def __init__(self, error_code=ErrorCode.CONCURRENCY_ERROR, message=None, **kwargs):
        super().__init__(error_code, message, **kwargs)
