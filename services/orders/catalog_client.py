"""Calls the catalog service over HTTP."""
import requests


class CatalogError(Exception):
    """The catalog refused the request, for example because stock is too low."""

    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


class CatalogUnavailable(Exception):
    """The catalog could not be reached or failed."""


class CatalogClient:
    def __init__(self, url):
        self.url = url

    def _post(self, product_id, action, quantity):
        try:
            response = requests.post(
                f"{self.url}/products/{product_id}/{action}",
                json={"quantity": quantity},
                timeout=5,
            )
        except requests.RequestException as error:
            raise CatalogUnavailable from error
        if response.status_code >= 500:
            raise CatalogUnavailable
        if not response.ok:
            raise CatalogError(response.json()["error"], response.status_code)
        return response.json()

    def reserve(self, product_id, quantity):
        return self._post(product_id, "reserve", quantity)

    def release(self, product_id, quantity):
        return self._post(product_id, "release", quantity)
