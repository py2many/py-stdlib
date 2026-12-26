set_option linter.unusedVariables false

def Year :=
  { y : Nat // 1 ≤ y ∧ y ≤ 9999 }

def Month :=
  { m : Nat // 1 ≤ m ∧ m ≤ 12 }

def Day :=
  { d : Nat // 1 ≤ d ∧ d ≤ 31 }

def Hour :=
  { h : Nat // 0 ≤ h ∧ h ≤ 23 }

def Minute :=
  { m : Nat // 0 ≤ m ∧ m ≤ 59 }

def Second :=
  { s : Nat // 0 ≤ s ∧ s ≤ 59 }

def Microsecond :=
  { u : Nat // 0 ≤ u ∧ u ≤ 999999 }

def is_leap_year (year : Year) : Bool :=
  Id.run
    (do
      let __match_subj_1 := (year.val % 400)
      if h1 : __match_subj_1 == 0 then
        return true
      else
        let __match_subj_2 := (year.val % 100)
        if h2 : __match_subj_2 == 0 then
          return false
        else
          return (year.val % 4) == 0)

def days_in_month (year : Year) (month : Month) : Nat :=
  Id.run
    (do
      let leap_flag : Nat := (if (is_leap_year year) then 1 else 0)
      if h1 : month.val == 2 then
        if h2 : leap_flag == 1 then
          return 29
        else
          return 28
      else
        if h3 : month.val == 4 then
          return 30
        else
          if h4 : month.val == 6 then
            return 30
          else
            if h5 : month.val == 9 then
              return 30
            else
              if h6 : month.val == 11 then
                return 30
              else
                return 31)

def is_valid_date (year : Nat) (month : Nat) (day : Nat) : Bool :=
  Id.run
    (do
      if h1 : year < 1 then
        return false
      else
        if h2 : year > 9999 then
          return false
        else
          if h3 : month < 1 then
            return false
          else
            if h4 : month > 12 then
              return false
            else
              if h5 : day < 1 then
                return false
              else
                let dim : Nat :=
                  (days_in_month ⟨year, by (try simp_all) <;> omega⟩ ⟨month, by (try simp_all) <;> omega⟩)
                return day ≤ dim)

def is_valid_time (hour : Nat) (minute : Nat) (second : Nat) (microsecond : Nat) : Bool :=
  Id.run
    (do
      if h1 : (hour < 0 || hour > 23) then
        return false
      if h2 : (minute < 0 || minute > 59) then
        return false
      if h3 : (second < 0 || second > 59) then
        return false
      if h4 : (microsecond < 0 || microsecond > 999999) then
        return false
      return true)

def timedelta_norm_micros (microseconds : Nat) (pre : microseconds ≥ 0) : { r : Nat // (0 ≤ r ∧ r < 1000000) } :=
  Id.run
    (do
      let out : Nat := (microseconds % 1000000)
      let ret : { r : Nat // (0 ≤ r ∧ r < 1000000) } :=
        (⟨out, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def timedelta_norm_seconds (seconds : Nat) (microseconds : Nat) (pre : seconds ≥ 0 ∧ microseconds ≥ 0) :
    { r : Nat // (0 ≤ r ∧ r < 86400) } :=
  Id.run
    (do
      let total_sec : Nat := (seconds + (microseconds / 1000000))
      let out : Nat := (total_sec % 86400)
      let ret : { r : Nat // (0 ≤ r ∧ r < 86400) } :=
        (⟨out, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def timedelta_norm_days (days : Nat) (seconds : Nat) (microseconds : Nat)
    (pre : days ≥ 0 ∧ seconds ≥ 0 ∧ microseconds ≥ 0) : Nat :=
  Id.run
    (do
      let total_sec : Nat := (seconds + (microseconds / 1000000))
      return (days + (total_sec / 86400)))

def parse_iso_digit (code : Nat) : Int :=
  Id.run
    (do
      if h1 : (code ≥ 48 && code ≤ 57) then
        return (code - 48)
      return (-(Int.ofNat 1)))

theorem leap_year_2000 : ((is_leap_year ⟨2000, by omega⟩) == true) = true := by native_decide

theorem leap_year_1900 : ((is_leap_year ⟨1900, by omega⟩) == false) = true := by native_decide

theorem leap_year_2024 : ((is_leap_year ⟨2024, by omega⟩) == true) = true := by native_decide

theorem feb_2024_days : ((days_in_month ⟨2024, by omega⟩ ⟨2, by omega⟩) == 29) = true := by native_decide

theorem feb_2023_days : ((days_in_month ⟨2023, by omega⟩ ⟨2, by omega⟩) == 28) = true := by native_decide

theorem valid_date_2024_02_29 : ((is_valid_date 2024 2 29) == true) = true := by native_decide

theorem invalid_date_2023_02_29 : ((is_valid_date 2023 2 29) == false) = true := by native_decide

theorem norm_micros_example : ((timedelta_norm_micros 2123456 (by omega)).val == 123456) = true := by native_decide

theorem norm_seconds_example : ((timedelta_norm_seconds 90060 1123456 (by omega)).val == 3661) = true := by
  native_decide

theorem norm_days_example : ((timedelta_norm_days 0 90060 1123456 (by omega)) == 1) = true := by native_decide
