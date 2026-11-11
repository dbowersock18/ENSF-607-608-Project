# Errors raised by services. Routes turn these into HTTP responses.


class NotFoundError(Exception):
    pass


class ForbiddenError(Exception):
    pass


class BadRequestError(Exception):
    pass


class DuplicateAccountError(Exception):
    pass


class ConflictError(Exception):
    # The request is valid, but not allowed in the record's current state
    # (e.g. completing an order that was cancelled).
    pass
