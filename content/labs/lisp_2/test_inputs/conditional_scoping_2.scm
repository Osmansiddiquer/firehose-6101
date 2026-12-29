(define (change op) (if ((define < op) 2 3) (define kind 1) (define kind 2)))  ; => something
(change <)  ; => 1
(change >)  ; => 2
kind  ; => SchemeNameError
(if (< 2 3) 5 6)  ; => 5
(if (> 2 3) 5 6)  ; => 6
