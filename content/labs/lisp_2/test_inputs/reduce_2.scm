(reduce (lambda (total n) (+ (* 10 total) n)) (list 1 9 5 8) 0)  ; => 1958
(reduce (lambda (a b) (if (> a b) a b)) (list 3 8 -2 5) 0)  ; => 8
(reduce append (list (list 1) () (list 2 3)) ())  ; => (1 2 3)
(reduce append (list (list 1) (list 2 3)) (list 0))  ; => (0 1 2 3)
(reduce (lambda (link n) (cons n link)) (list 1 2 3) ())  ; => (3 2 1)
(define val 4)  ; => 4
(reduce (lambda (a b) (+ a (* b val))) (list 1 1 1) 0)  ; => 12
