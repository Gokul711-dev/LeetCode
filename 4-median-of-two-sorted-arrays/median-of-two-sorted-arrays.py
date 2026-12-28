class Solution:
    def findMedianSortedArrays(self, nums1: list[int], nums2: list[int]) -> float:
        # Ensure nums1 is the smaller array
        if len(nums1) > len(nums2):
            nums1, nums2 = nums2, nums1

        m, n = len(nums1), len(nums2)
        half = (m + n + 1) // 2   # size of left half (ceil for odd)

        lo, hi = 0, m
        while lo <= hi:
            i = (lo + hi) // 2          # cut in nums1
            j = half - i                # cut in nums2 (determined)

            # Sentinels for out-of-bounds
            left1  = nums1[i - 1] if i > 0 else float('-inf')
            right1 = nums1[i]     if i < m else float('inf')
            left2  = nums2[j - 1] if j > 0 else float('-inf')
            right2 = nums2[j]     if j < n else float('inf')

            if left1 <= right2 and left2 <= right1:
                # Found the correct partition
                if (m + n) % 2 == 1:
                    return float(max(left1, left2))
                return (max(left1, left2) + min(right1, right2)) / 2

            if left1 > right2:
                hi = i - 1      # cut nums1 too far right → go left
            else:
                lo = i + 1      # cut nums1 too far left → go right

        return 0.0  # unreachable for valid input