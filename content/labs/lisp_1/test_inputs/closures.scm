(define make-scaler (lambda (factor) (lambda (n) (* factor n))))  ; => something
(define triple (make-scaler 3))  ; => something
(triple 14)  ; => 42
((make-scaler 5) 8)  ; => 40
(triple ((make-scaler 2) (triple 7)))  ; => 126
