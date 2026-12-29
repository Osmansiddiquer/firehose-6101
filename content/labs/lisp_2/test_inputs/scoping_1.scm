(define (discount price) (- price 5))  ; => something
(define price 90)  ; => 90
(discount 30)  ; => 25
price  ; => 90
(discount price)  ; => 85
price  ; => 90
