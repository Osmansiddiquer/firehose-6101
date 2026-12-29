(define (even? n) (if (equal? n 0) #t (if (equal? n 1) #f (even? (- n 2)))))  ; => something
(define (next n) (if (even? n) (/ n 2) (+ (* 3 n) 1)))  ; => something
(define (path n) (if (equal? n 1) (list 1) (cons n (path (next n)))))  ; => something
(path 6)  ; => (6 3.0 10.0 5.0 16.0 8.0 4.0 2.0 1)
(length (path 7))  ; => 17
(define (longest start stop best) (if (equal? start stop) best (let ((size (length (path start)))) (longest (+ start 1) stop (if (> size (car best)) (cons size start) best)))))  ; => something
(longest 1 13 (cons 0 0))  ; => (20 . 9)
