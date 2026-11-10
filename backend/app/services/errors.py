# Errors raised by services. Routes turn these into HTTP responses.


class NotFoundError(Exception):
    pass


class ForbiddenError(Exception):
    pass


class BadRequestError(Exception):
    pass


class DuplicateAccountError(Exception):
    pass

