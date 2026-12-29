(filter (lambda (n) (> n 2)) (list 1 2 3 4 0 9))  ; => (3 4 9)
(filter (lambda (n) #t) (list 1 2 3))  ; => (1 2 3)
(filter (lambda (n) #f) (list 1 2 3))  ; => ()
(filter (lambda (n) #t) ())  ; => ()
(define (positive? n) (> n 0))  ; => something
(define mixed (list -4 6 0 -1 2.5 6))  ; => (-4 6 0 -1 2.5 6)
(filter positive? mixed)  ; => (6 2.5 6)
mixed  ; => (-4 6 0 -1 2.5 6)
