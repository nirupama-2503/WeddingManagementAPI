class ResourceNotFoundException(Exception):
    pass


class EventNotFoundException(ResourceNotFoundException):
    pass


class VendorNotFoundException(ResourceNotFoundException):
    pass


class GuestNotFoundException(ResourceNotFoundException):
    pass


class ExpenseNotFoundException(ResourceNotFoundException):
    pass