/*
 * Test Program for the C-Subset Transpiler
 * Exercises: variables, arithmetic, if/else, while, for
 */
int a = 10;
int b = 20;
float pi = 3.14;
int max = 0;

// If-else: find the maximum of a and b
if (a > b) {
    max = a;
} else {
    max = b;
}

// While loop: count down from max
int count = max;
while (count > 0) {
    count = count - 1;
}

// For loop: compute sum of 1 to 5
int sum = 0;
int i = 0;
for (i = 1; i <= 5; i = i + 1) {
    sum = sum + i;
}

// Nested if inside while
int n = 10;
while (n > 0) {
    if (n > 5) {
        n = n - 2;
    } else {
        n = n - 1;
    }
}
