from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class BiasharaPagination(PageNumberPagination):
    """
    Standard pagination for the Biashara platform.
    Allows clients to customize page size via ?page_size=N.
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        page = self.page
        count = page.paginator.count if page is not None else 0
        next_link = self.get_next_link()
        previous_link = self.get_previous_link()

        request = self.request
        page_size = self.get_page_size(request) if request is not None else self.page_size

        return Response(
            {
                "count": count,
                "next": next_link,
                "previous": previous_link,
                "page_size": page_size,
                "results": data,
            },
        )
