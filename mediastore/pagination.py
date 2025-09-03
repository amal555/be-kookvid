from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

class CustomPageNumberPagination(PageNumberPagination):
    page_size = 2  # default
    page_size_query_param = 'limit'  # allow ?limit=20
    max_page_size = 100  # safety limit

    def get_paginated_response(self, data):
        return Response({
            'count': self.page.paginator.count,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'data': data  # changed from "results" to "data"
        })