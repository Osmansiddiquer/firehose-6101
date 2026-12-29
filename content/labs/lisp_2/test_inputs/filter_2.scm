(define limit 3)  ; => 3
(define (longer? link) (> (length link) limit))  ; => something
(filter longer? (list (list 1 2 3 4) (list 1) () (list 5 6 7 8 9)))  ; => ((1 2 3 4) (5 6 7 8 9))
(define (outside low high) (lambda (n) (or (< n low) (> n high))))  ; => something
(filter (outside 10 20) (list 5 10 15 20 25))  ; => (5 25)
(define f 1)  ; => 1
(filter (lambda (n) (equal? n f)) (list 1 2 1 3))  ; => (1 1)
limit  ; => 3
