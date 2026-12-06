-- Alternative state: both centres moved on to the next business day; new orders and deliveries carry day 32.
UPDATE centres SET business_day = business_day + 1;
