1. Orders are identified by `order_no`. The allowed status changes are PENDING -> PAID, PENDING -> CANCELLED, PAID -> PACKED, PAID -> CANCELLED and PACKED -> SHIPPED; any other change must not happen. Every status change adds one `status_history` row with the old and the new status.
2. Payment (PENDING -> PAID): every item of the order must be available, i.e. `on_hand` - `reserved` >= the ordered quantity; then `reserved` increases by the quantity of each item and `paid_seq` becomes the highest `paid_seq` + 1. If an item is not available, nothing may change.
3. Packing the next order: the PAID order with the lowest `paid_seq` (paid first) becomes PACKED. Packing a named order requires it to be PAID.
4. Shipping (PACKED -> SHIPPED): the tracking number is stored, and for each item `on_hand` and `reserved` both decrease by the quantity.
5. Cancelling a PENDING or PAID order: a PAID order's items are released (`reserved` decreases by the quantity). PACKED and SHIPPED orders cannot be cancelled.
6. Items, customers and `paid_seq` of other orders never change; inventory rows are never added or removed.
