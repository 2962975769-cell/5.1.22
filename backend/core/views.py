from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.exceptions import APIException
from core.errors import (
    PlatformException, ErrorCode, NotFoundException,
    PermissionException, ValidationException, BusinessException
)
import logging

logger = logging.getLogger(__name__)


class BaseViewSet(viewsets.ModelViewSet):
    error_code_map = {
        status.HTTP_400_BAD_REQUEST: ErrorCode.VALIDATION_ERROR,
        status.HTTP_401_UNAUTHORIZED: ErrorCode.AUTHENTICATION_FAILED,
        status.HTTP_403_FORBIDDEN: ErrorCode.PERMISSION_DENIED,
        status.HTTP_404_NOT_FOUND: ErrorCode.RESOURCE_NOT_FOUND,
        status.HTTP_409_CONFLICT: ErrorCode.CONFLICT_ERROR,
        status.HTTP_500_INTERNAL_SERVER_ERROR: ErrorCode.SYSTEM_ERROR,
    }
    
    def get_object_or_404(self, error_code=ErrorCode.RESOURCE_NOT_FOUND, **kwargs):
        try:
            return self.queryset.get(**kwargs)
        except self.queryset.model.DoesNotExist:
            raise NotFoundException(error_code)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        context['view'] = self
        return context
    
    def handle_exception(self, exc):
        if isinstance(exc, PlatformException):
            logger.warning(f"PlatformException: {exc.message}", exc_info=False)
            return Response(
                exc.to_dict(),
                status=self._get_status_from_error_code(exc.error_code)
            )
        
        if isinstance(exc, APIException):
            error_code = self.error_code_map.get(
                exc.status_code,
                ErrorCode.SYSTEM_ERROR
            )
            logger.warning(f"APIException: {str(exc)}", exc_info=False)
            return Response(
                {
                    'code': error_code.value,
                    'message': str(exc),
                    'error': error_code.name
                },
                status=exc.status_code
            )
        
        logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
        return Response(
            {
                'code': ErrorCode.SYSTEM_ERROR.value,
                'message': '系统内部错误',
                'error': ErrorCode.SYSTEM_ERROR.name
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    def _get_status_from_error_code(self, error_code):
        status_map = {
            ErrorCode.VALIDATION_ERROR: status.HTTP_400_BAD_REQUEST,
            ErrorCode.MISSING_REQUIRED_FIELD: status.HTTP_400_BAD_REQUEST,
            ErrorCode.INVALID_FORMAT: status.HTTP_400_BAD_REQUEST,
            
            ErrorCode.AUTHENTICATION_FAILED: status.HTTP_401_UNAUTHORIZED,
            ErrorCode.TOKEN_EXPIRED: status.HTTP_401_UNAUTHORIZED,
            ErrorCode.INVALID_CREDENTIALS: status.HTTP_401_UNAUTHORIZED,
            
            ErrorCode.PERMISSION_DENIED: status.HTTP_403_FORBIDDEN,
            ErrorCode.INSUFFICIENT_PRIVILEGES: status.HTTP_403_FORBIDDEN,
            ErrorCode.RESOURCE_ACCESS_DENIED: status.HTTP_403_FORBIDDEN,
            
            ErrorCode.RESOURCE_NOT_FOUND: status.HTTP_404_NOT_FOUND,
            ErrorCode.VEHICLE_NOT_FOUND: status.HTTP_404_NOT_FOUND,
            ErrorCode.USER_NOT_FOUND: status.HTTP_404_NOT_FOUND,
            ErrorCode.EVENT_NOT_FOUND: status.HTTP_404_NOT_FOUND,
            ErrorCode.ORDER_NOT_FOUND: status.HTTP_404_NOT_FOUND,
            
            ErrorCode.CONFLICT_ERROR: status.HTTP_409_CONFLICT,
            ErrorCode.DUPLICATE_REGISTRATION: status.HTTP_409_CONFLICT,
            ErrorCode.EVENT_ALREADY_REGISTERED: status.HTTP_409_CONFLICT,
            ErrorCode.ORDER_ALREADY_ACCEPTED: status.HTTP_409_CONFLICT,
            
            ErrorCode.BUSINESS_ERROR: status.HTTP_400_BAD_REQUEST,
            ErrorCode.INSUFFICIENT_CREDIT_SCORE: status.HTTP_403_FORBIDDEN,
            ErrorCode.EVENT_REGISTRATION_CLOSED: status.HTTP_400_BAD_REQUEST,
            ErrorCode.EVENT_FULL: status.HTTP_400_BAD_REQUEST,
            ErrorCode.INVALID_OPERATION: status.HTTP_400_BAD_REQUEST,
            ErrorCode.ORDER_STATUS_INVALID: status.HTTP_400_BAD_REQUEST,
            
            ErrorCode.CONCURRENCY_ERROR: status.HTTP_409_CONFLICT,
            ErrorCode.RESOURCE_LOCKED: status.HTTP_423_LOCKED,
            ErrorCode.VERSION_CONFLICT: status.HTTP_409_CONFLICT,
            ErrorCode.OVERSOLD_ERROR: status.HTTP_400_BAD_REQUEST,
        }
        
        return status_map.get(error_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def success_response(self, data=None, message='操作成功', **kwargs):
        response_data = {
            'code': ErrorCode.SUCCESS.value,
            'message': message,
            **kwargs
        }
        if data is not None:
            response_data['data'] = data
        return Response(response_data, status=status.HTTP_200_OK)
    
    def created_response(self, data=None, message='创建成功', **kwargs):
        response_data = {
            'code': ErrorCode.SUCCESS.value,
            'message': message,
            **kwargs
        }
        if data is not None:
            response_data['data'] = data
        return Response(response_data, status=status.HTTP_201_CREATED)
    
    def no_content_response(self, message='操作成功'):
        return Response(
            {
                'code': ErrorCode.SUCCESS.value,
                'message': message
            },
            status=status.HTTP_204_NO_CONTENT
        )
