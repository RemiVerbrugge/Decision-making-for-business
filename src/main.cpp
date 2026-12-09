//
//  main.cpp
//  example code for students Decision Making For Business
//
//  Created by Jakob Snauwaert on 24/05/21.
//  Copyright (c) 2021 Jakob Snauwaert. All rights reserved.
//

#include <iostream>
#include <math.h>
#include <stdio.h>
#include <stdlib.h> 
#include <string.h>
#include <time.h>
#include <assert.h>
#include <string>
#include <algorithm>
#include <filesystem>
#include <vector>
#include <map>

/*  DMB Group 3 - changes to the course template (Prof. Vanhoucke, J. Snauwaert).
    Every change is marked with "FIX G3" and a number:
    FIX G3-1  read_input closed the same FILE* twice (undefined behaviour).
    FIX G3-2  consecutive-days checks used the leftover global j (=5) as tolerance;
              the last run of the horizon was never checked.
    FIX G3-3  the same-shift-type check also counted runs of days off (max_cons for
              the free shift is 0, so every run of days off counted as a violation).
    FIX G3-4  min/max assignments were int * float (truncated); now rounded.
    FIX G3-5  comment of add_nurse_to_day_shift listed the wrong codes.
    FIX G3-6  department can be given on the command line: ./roster B
    FIX G3-7  input and output in data/input and data/output/<step>/ instead of one folder files/

    Additions DMB Group 3 (Case E, Giano's assignment procedure):
    ./roster A assign [N] [plan]  runs the assignment procedure (steps 0..N, default 4) instead of the monthly roster;
                            "plan": step 3 uses the hires of our integrated model (Hire_plan_dpt_X.txt) = our advice
    STEP 0  budget per nurse type x line of work (unit: 1 line = 1 full-time nurse, employment rate 1.00)
    STEP 1  preference score per nurse x budget component (Table 17); assign best matches, score <= 10
            run in two variants: LITERAL (case text) and FIT (chosen; on equal score prefer a component
            where the nurse fits without exceeding the budget)
    STEP 2  assign the nurses that are still unassigned to open components of their type (lowest score first)
    STEP 3  hire nurses for the open budget, three variants:
            LITERAL   full-time hires until every component is satisfied (case text, no rate given)
            CONTRACT  full-time for every full open place, one part-time for the rest with the smallest rate
                      of Table 17 (0.50 / 0.75 / 1.00) that covers it   <- chosen within Giano's procedure
            ROUND     full-time hires only where at least 0.50 is open (rounding)
            PLAN      (with "plan") the number, type and rate of the hires come from the integrated hiring + rostering
                      model (scripts/exact_roster.py, write_hire_plan: current staff + 25% buffer); each hire is placed
                      on the open line of her type with the most open budget   <- our advice, final roster
            Firing: only needed if nurses are left after step 2 (staff above budget).
    STEP 4  write the template input for the monthly roster: Personnel_dpt_X.txt and Cyclic_roster_dpt_X.txt,
            one row per nurse (current + hired), in the same order. Hired nurses get preference 5 everywhere.
    STEP 5  monthly roster with the vertical rostering approach of the hospital: ./roster A (procedure())
    STEP 6  improvement with a horizontal phase and a vertical exchange (table 9.18): ./roster A improve [lambda]
    Rest time: no early/late after a night (case) and no early after a late (11 h rest, Belgian law, group
            decision 21/11); add "rest6" on the command line for the case text only.
    Constraints: 12-16 assignments per 28 days (scaled by employment rate; 16 = a 36 h week, paid as 36 h: 1 FTE in
            Case D = one 4-on/3-off line; group decision 1 Dec), 1-6 consecutive working days, 1-6 consecutive per
            shift type, 0-16 per shift type, no identical weekends.
            Sensitivities on the command line: "week38" (38 h, 12-17 shifts) and "week40" (40 h, prof: "+-40 hrs", 12-18).
    Analysis runs (scripts/two_week_cycle.py), never needed for the base roster:
            "out=DIR"  all step folders under DIR instead of data/output (the base output is not touched)
            "cycle2w"  lines with a 14-day cycle (5 on / 2 off, 3 on / 4 off) read from DIR/input/Lines_dpt_X.txt (needs out=)
            "seed=N"   seed of the random number generator instead of 1000 (needs out=)  */

const double BASE_WEEK_HOURS = 36.0;   ///< DMB Group 3: full-time week, 36 h paid as 36 h (1 FTE in Case D = one 4/3 line)
double WEEK_HOURS = BASE_WEEK_HOURS;   ///< sensitivities: "week38" = 38 h, "week40" = 40 h (prof: +-40)

#define NURSES 100
#define DAYS 30
#define SHIFTS	5
#define TYPES	2

/** FOLDERS (DMB Group 3): run the program from the repository root */
const char *DIR_INPUT   = "data/input/";               ///< written by scripts/make_inputs.py
const char *DIR_STEP0   = "data/output/step0_budget/";
const char *DIR_STEP1   = "data/output/step1_preferences/";
const char *DIR_STEP3   = "data/output/step3_hiring/";
const char *DIR_STEP4   = "data/output/step4_template_input/";
const char *DIR_MONTHLY = "data/output/step5_monthly_roster/";
const char *DIR_STEP6   = "data/output/step6_improved_roster/";
const char *DIR_LINES   = DIR_INPUT;                   ///< Lines_dpt_X.txt; "cycle2w": DIR/input/

/** ANALYSIS OPTIONS (DMB Group 3): defaults = base roster */
int CYCLE_LEN = 7;          ///< cycle of a line of work in days: 7 (S3, 4 on / 3 off) or 14 ("cycle2w": 5-2 / 3-4)
unsigned SEED = 1000;       ///< "seed=N"; 1000 = the seed of the template
std::string OUT_DIRS[8];    ///< storage of the folder names for "out=DIR"

/** GENERIC PROCEDURE VARIABLES */
double elapsed_time; clock_t start_time; ///< Keep track of CPU time
int seed; ///< Seed of the random number generator
char filename[500]; ///< Character array used to store the input filename
FILE *input;
FILE *output;
int i, j, k, l, m,  hh, a, kk, h1, h2, a1; ///< Counting variables used in for loops

/** GENERIC PERSONNEL ROSTERING VARIABLES */
char department[10]; ///< The department name
int number_days; ///< The number of days in the planning horizon
int number_nurses; ///< The number of nurses in a department
int number_shifts; ///< The number of shifts used in the shift system
int shift_code; ///< The code of the shift used for shift encoding

/** VARIABLES SHIFT SYSTEM */
int hrs[SHIFTS]; ///< The duration of each shift
int req[DAYS][SHIFTS]; ///< The requirements for each shift type on each day
int shift[SHIFTS]; ///< The shifts
int start_shift[SHIFTS]; ///< The start times for each shift
int end_shift[SHIFTS]; ///< The end times for each shift
int length;

/** VARIABLES PERSONNEL CHARACTERISTICS */
int number_types; ///< The number of nurse types
int nurse_type[NURSES]; ///< The type of each nurse
int pref[NURSES][DAYS][SHIFTS]; ///< The preference of each nurse to work a certain shift type on a certain day
float nurse_percent_employment[NURSES]; ///< The employment rates for the nurses
std::string personnel_number[NURSES]; ///< The personnel number for each nurse

/** VARIABLES PERSONNEL ROSTER */
int cyclic_roster[NURSES][DAYS]; ///< The cyclic roster
int monthly_roster[NURSES][DAYS]; ///< The operational nurse roster

/** VARIABLES MONTHLY ROSTER RULES */
int min_ass[NURSES]; ///< The minimum number of assignments for each nurse
int max_ass[NURSES]; ///< The maximum number of assignments for each nurse
int weekend; ///< The day the weekend starts
int identical[NURSES]; ///< Identical weekend constraint for each nurse
int max_cons[NURSES][SHIFTS]; ///< Maximum consecutive work days for each nurse and shift type
int min_cons[NURSES][SHIFTS];///< Minimum consecutive work days for each nurse and shift type
int min_shift[NURSES][SHIFTS];///< Minimum work days for each nurse and shift type
int max_shift[NURSES][SHIFTS];///< Maximum work days for each nurse and shift type
int min_cons_wrk[NURSES];
int max_cons_wrk[NURSES];
int extreme_max_cons[NURSES][SHIFTS];
int extreme_min_cons[NURSES][SHIFTS];
int extreme_max_cons_wrk;
int extreme_min_cons_wrk;

/** EVALUATION VARIABLES */
int count_ass, count_cons_wrk, count_cons, count_shift[SHIFTS]; ///< counters used for evaluation
int scheduled[TYPES][DAYS][SHIFTS];
int violations[DAYS * SHIFTS]; ///< Keeping track of all the violations in the operational nurse roster

/**
 This function decodes the shift encoding used by the algorithm into the shift encoding used by the user
 */
void shift_decoding(int shift_code)
{
    for (a1 = 0; a1 < number_shifts; a1++)
    {
        if (shift[a1] == shift_code)
        break;
    }
}
/**
 This function reads the shift system used for a hospital department. The function assumes the existence of a directory files in the source directory of main.cpp. If changes are made to the relative path or to the file names, the variable filename should be adapted by the user.
 */
void read_shift_system()
{
    strcpy(filename, DIR_INPUT);  strcat(filename, "Shift_system_dpt_");
    strcat(filename, department);
    strcat(filename, ".txt");
    input = fopen(filename, "r");
    
    
    /** PAY ATTENTION: The number of shifts and the start_shift and end_shift values will be transformed to the shift encoding used in the algorithm
     e.g. if your first shift is start_shift = 6 am and end_shift on 3 pm >> late shift >> ID in algorithm = 2 */
    
    /// Read the number of shifts and their length
    fscanf(input, "%d\t%d\t", &number_shifts, &length);
    
    
    /// Read start times of the different shifts
    for (k = 1; k <= number_shifts; k++)
        fscanf(input, "%d\n", &start_shift[k]);
    
    i = 0;
    /// PAY ATTENTION: Shift encoding used in the algorithm >> if number_shifts < 5 then some shift coverage requirements are zero
    
    /**SHIFT ENCODING SYSTEM*/
    /** Early shift		Code 0
       Day shift		Code 1
       Late shift		Code 2
       Night shift		Code 3
       Day off			Code 4*/
    
    for (k = 1; k <= number_shifts; k++)
    {
        /// If the shifts start at 3 am or 6 am we define an early shift (and there is no other shift defined as an early shift)
        if ((start_shift[k] >= 3) && (start_shift[k] < 9) && (req[i][0] == 0))
        {
            fscanf(input, "%d\t", &req[i][0]);
            shift[k] = 0;
        }
        else if ((start_shift[k] >= 3) && (start_shift[k] < 9) && (req[i][0] != 0))
        {
            fscanf(input, "%d\t", &req[i][1]);
            shift[k] = 1;
        }
        /// If the shifts start at 9 am we define a day shift (and there is no other shift defined as a day shift)
        if ((start_shift[k] >= 9) && (start_shift[k] < 12) && (req[i][1] == 0))
        {
            fscanf(input, "%d\t", &req[i][1]);
            shift[k] = 1;
        }
        else if ((start_shift[k] >= 9) && (start_shift[k] < 12) && (req[i][1] != 0))
        {
            fscanf(input, "%d\t", &req[i][2]);
            shift[k] = 2;
        }
        /// If the shifts start at 12 am, 3 pm or 6 pm we define a late shift (and there is no other shift defined as a late shift)
        if ((start_shift[k] >= 12) && (start_shift[k] < 21) && (req[i][2] == 0))
        {
            fscanf(input, "%d\t", &req[i][2]);
            shift[k] = 2;
        }
        else if ((start_shift[k] >= 12) && (start_shift[k] < 21) && (req[i][2] != 0))
        {
            fscanf(input, "%d\t", &req[i][3]);
            shift[k] = 3;
        }
        /// If the shifts start at 9 pm or 12 pm we define a night shift (and there is no other shift defined as a night shift)
        if (((start_shift[k] >= 21) || (start_shift[k] < 3)) && (req[i][3] == 0))
        {
            fscanf(input, "%d\t", &req[i][3]);
            shift[k] = 3;
        }
        else if (((start_shift[k] >= 21) || (start_shift[k] < 3)) && (req[i][3] != 0))
            printf("Read problem shifts input");
    }
    /// According to the input data, the day off (code 0) is associated with shift 4 (the free shift).
    shift[0] = 4;
    
    /// Determine the end times of the shifts
    for (m = 1; m <= number_shifts; m++)
    {
        if (start_shift[m]+length < 24)
        {
            hrs[shift[m]] = length;
            end_shift[m] = start_shift[m] + length;
        }
        else
        {
            hrs[shift[m]] = length;
            end_shift[m] = hrs[shift[m]]+start_shift[m]-24;
        }
    }
    
    /// The free shift contains no duty time
    hrs[shift[0]] = 0;
    
    /// Copy staffing requirements to the other days
    for (i = 1; i < number_days; i++)
    {
        for (j = 0; j <= number_shifts; j++)
            req[i][shift[j]] = req[0][shift[j]];
    }
    
    /// Increase the number of shifts by one as a day off is also considered as a shift, i.e. the free shift
    number_shifts++;
    
    fclose(input);
}
/**
This function reads the preferences for all nurses for a department, and other characteristics. The function assumes the existence of a directory files in the source directory of main.cpp. If changes are made to the relative path or to the file names, the variable filename should be adapted by the user.
*/
void read_personnel_characteristics()
{
    
    strcpy(filename, DIR_STEP4);  strcat(filename, "Personnel_dpt_");
    strcat(filename, department);
    strcat(filename, ".txt");
    input = fopen(filename, "r");
    number_types = TYPES;
    
    /**Read the monthly preferences of the nurses provided in the exhibits
     - REMARK:	If the number of nurses is smaller than the original number of nurses in the exhibits, pick the preference of the right nurses
     - REMARK:  If the number of nurses is higher than the original number of nurses in the exhibits, add extra nurses to the input file with a preference score of 5 for all shifts on all days (one line consists of 5 x 28 = 140 numbers).*/
    char number[15];
    for (k = 0; k < number_nurses; k++)
    {
        fscanf(input, "%s\t", number);
        personnel_number[k] = number;
        for (i = 0; i < number_days; i++)
        {
            for (j = 0; j < 5; j++)
                fscanf(input, "%d\t", &pref[k][i][j]);
        }
        /// Read the percentage of employment and skill type of the nurses
        fscanf(input, "%f\t%d\t", &nurse_percent_employment[k], &nurse_type[k]);
        nurse_type[k]--;
    }
    fclose(input);
}
/**
This function reads the cyclical roster for a department. The function assumes the existence of a directory files in the source directory of main.cpp. If changes are made to the relative path or to the file names, the variable filename should be adapted by the user.
*/
void read_cyclic_roster()
{
    /** use your own shift ranking used in the input screen of read_shift_system >> it will be automatically transformed to the shift encoding used in the algorithm */
    strcpy(filename, DIR_STEP4);  strcat(filename, "Cyclic_roster_dpt_");
    strcat(filename, department);
    strcat(filename, ".txt");
    input = fopen(filename, "r");
    
    /// Read the number of nurses employed in the department under study
    fscanf(input, "%d\t", &number_nurses);
    
    /**Read the cyclic roster of all nurses
     - REMARK:	If the number of nurses is smaller than the original number of nurses in the exhibits, pick the cyclic roster of the right nurses
     - REMARK:  If the number of nurses is higher than the original number of nurses in the exhibits, add extra nurses to the input file with a new cyclic roster (one line consists of 28 numbers).
     */
    
    
    /**  Redefinition of the chosen shift system to the system of 5 shifts conform with the input data
        If the chosen shift system consists of 2 shifts, then 1 = shift 1; 2 = shift 2; 0 = Day off (free shift); based on the definition of the start and end times these shifts are tranlated to a 5-shift system.*/
    
    for (k = 0; k < number_nurses; k++)
    {
        for (i = 0; i < number_days; i++)
        {
            fscanf(input, "%d\t", &l);
            cyclic_roster[k][i] = shift[l];
        }
    }
    
    fclose(input);
}
/**
This function reads the monthly roster rules for a department. The function assumes the existence of a directory files in the source directory of main.cpp. If changes are made to the relative path or to the file names, the variable filename should be adapted by the user.
*/
void read_monthly_roster_rules()
{
    /** PAY ATTENTION: use your own shift ranking used in the input screen of read_shift_system >> it will be automatically transformed to the shift encoding used in the algorithm */
    for (k = 0; k < number_nurses; k++)
    {
        strcpy(filename, DIR_INPUT);  strcat(filename, "Constraints_dpt_");
        strcat(filename, department);
        strcat(filename, ".txt");
        input = fopen(filename, "r");
        
        
        /// Read the min/max number of assignments over the complete scheduling period
        fscanf(input, "%d %d", &min_ass[k], &max_ass[k]);
        if (fabs(WEEK_HOURS - BASE_WEEK_HOURS) > 0.1) max_ass[k] = (int) lround(WEEK_HOURS * 4 / 9);   ///< sensitivity: 17 (38 h) or 18 (40 h) instead of 16
        /// Calculate the proportional number of assignments according to the percentage of employment
        /// FIX G3-4: round instead of truncating int * float
        min_ass[k] = (int) lround(min_ass[k] * nurse_percent_employment[k]);
        max_ass[k] = (int) lround(max_ass[k] * nurse_percent_employment[k]);
        
        /// Read the min/max number of consecutive work days
        fscanf(input, "%d %d", &min_cons_wrk[k], &max_cons_wrk[k]);
        
        extreme_max_cons_wrk = 10;	extreme_min_cons_wrk = 1;
        
        /// Read in first the constraints with respect to the working shifts
        for (i = 1; i < number_shifts; i++)
        {
            // Read the min/max number of consecutive work days per shift type
            fscanf(input, "%d %d", &h1, &h2);
            min_cons[k][shift[i]] = h1;
            max_cons[k][shift[i]] = h2;
            extreme_max_cons[k][shift[i]] = 10;	extreme_min_cons[k][shift[i]] = 1;
        }
        /// Read the min/max number of assignments per shift type over the complete scheduling period
        for(i=1; i < number_shifts; i++)
        {
            fscanf(input, "%d %d", &min_shift[k][shift[i]], &max_shift[k][shift[i]]);
        }
        
        /// Read the identical weekend constraint. If identical assignments have to be given to nurse k in the weekend, identical = 1. If no identical assignments have to be given to nurse k in the weekend, identical = 0.
        char identical_string[15];
        fscanf(input, "\n%s", identical_string);
        
        if(identical_string[0]=='Y')
        {
            identical[k]=1;
        }
        else
        {
            identical[k]=0;
        }
        fclose(input);
    }
}
/**
This function reads all the input files.
*/
void read_input()
{
    read_shift_system();						///< Read the characteristics of the shift system
    
    for (k = 0; k < number_nurses; k++)			///< Initialise cyclic roster
    {	for (i = 0; i < number_days; i++)
        cyclic_roster[k][i] = 0;
    }
    
    read_cyclic_roster();						///< Read the cyclic roster for the personnel member
    read_personnel_characteristics();			///< Read the characteristics of the employed personnel
    read_monthly_roster_rules();				///< Read the constraint set for constructing a monthly roster
    number_shifts = 5;							///< Set the number of shifts to 5 in order to meet the input data
    /// FIX G3-1: every reader already closes its own file; a second fclose(input) is undefined behaviour
}
/**
 This function prints the dummy monthly roster output based on the input files provided by the students.
 */
void print_output()
{
    /** Output is displayed with the shift numbering introduced by the student*/
    strcpy(filename, DIR_MONTHLY);  strcat(filename, "Monthly_Roster_dpt_");
    strcat(filename, department);
    strcat(filename, ".txt");
    output = fopen(filename, "w");
    
    for (k = 0; k < number_nurses; k++)
    {
        fprintf(output, "%s\t", personnel_number[k].c_str());
        for (i = 0; i < number_days; i++)
        {
            shift_decoding(monthly_roster[k][i]);
            fprintf(output, "%d\t", a1);
        }
        fprintf(output, "\n");
    }
    fclose(output);
}
/**
 This function evaulates a line of work for a nurse using some basic performance measures. The students can adapt these measures if desired.
 */
void evaluate_line_of_work()
{
    /** Define more measures of performance if necessary/desired*/
    
    hh = 0;
    count_ass = 0;count_cons_wrk = 0;count_cons = 0;
    for (l = 0; l < number_shifts; l++)	count_shift[l] = 0;
    
    a = monthly_roster[i][0];
    
    /// Sum the preference score
    violations[0] += pref[i][0][a];
    /** Day off = 4, working day = 0, 1, 2 and 3 */
    if (a < 4)
    {
        count_ass++;	count_cons_wrk++;	count_cons++;
    }
    
    count_shift[a]++;
    kk = nurse_type[i];
    scheduled[kk][0][a]++;
    
    for (k = 1; k < number_days; k++)
    {
        h1 = monthly_roster[i][k];
        h2 = monthly_roster[i][k - 1];
        /// Succession
        scheduled[kk][k][h1]++;
        /// Sum the preference score
        violations[0] += pref[i][k][h1];
        
        /// Minimum - Maximum number of assignments (assignments of each shift type)
        /// Day off = 4, working day = 0, 1, 2 and 3 //
        if (h1 < 4)
            count_ass++;
        
        count_shift[h1]++;
        
        
        /// Minimum - Maximum number of consecutive assignments
        /// Day off = 4, working day = 0, 1, 2 and 3 
        if (h1 < 4)
            count_cons_wrk++;
        else if ((h1 == 4) && (h2 < 4))
        {
            /// Sum the number of times the maximum consecutive assignments constraint is violated
            if (count_cons_wrk > max_cons_wrk[i])     /// FIX G3-2: no "+ j"
                violations[1]++;
            count_cons_wrk = 0;
        }
        
        /// Minimum - Maximum number of consecutive assignments of same working shifts
        
        if (h1 != h2)
        {
            /// Sum the number of times the maximum consecutive assignments of the same shift type constraint is violated
            if ((h2 < 4) && (count_cons > max_cons[i][h2]))     /// FIX G3-2 + G3-3: no "+ j", only working shifts
                violations[2]++;
            count_cons = 0;
            count_cons++;
        }
        else
        {
            count_cons++;
        }
    }
    /// FIX G3-2: also check the run that is still open on the last day of the horizon
    if (count_cons_wrk > max_cons_wrk[i])
        violations[1]++;
    if ((monthly_roster[i][number_days - 1] < 4) && (count_cons > max_cons[i][monthly_roster[i][number_days - 1]]))
        violations[2]++;
    
    /// Sum the number of times the constraint 'Minimum number of assignments' is violated.
    if (count_ass < min_ass[i])
        violations[3]++;
    /// Sum the number of times the constraint 'Maximum number of assignments' is violated.
    if (count_ass > max_ass[i])
        violations[4]++;
    
}
/**
 Evaluation of the personnel schedule constructed by the students.
 */
void evaluate_solution()
{
    strcpy(filename, DIR_MONTHLY);  strcat(filename, "Violations_dpt_");
    strcat(filename, department);
    strcat(filename, ".txt");
    output = fopen(filename, "w");
    
    for (kk = 0; kk < number_types; kk++)
    {
        for (i = 0; i < number_days; i++)
        {
            for (j = 0; j < number_shifts; j++)
                scheduled[kk][i][j] = 0;
        }
    }
    
    for (i = 0; i < 20; i++)
        violations[i] = 0;
    
    for (i = 0; i < number_nurses; i++)
    {
        evaluate_line_of_work();
    }
    
    fprintf(output, "The total preference score is %d.\n", violations[0]);
    fprintf(output, "The constraint 'maximum number of consecutive working days' is violated %d times.\n", violations[1]);
    fprintf(output, "The constraint 'maximum number of consecutive working days per shift type' is violated %d times.\n", violations[2]);
    fprintf(output, "The constraint 'minimum number of assignments' is violated %d times.\n", violations[3]);
    fprintf(output, "The constraint 'maximum number of assignments' is violated %d times.\n\n", violations[4]);
    
    fprintf(output, "The staffing requirements are violated as follows:\n");
    for (i = 0; i < number_days; i++)
    {
        for (j = 0; j < number_shifts - 1; j++)
        {	a = 0;
            for (kk = 0; kk < number_types; kk++)
                a += scheduled[kk][i][j];
            shift_decoding(j);
            if (a < req[i][j])
                fprintf(output, "There are too few nurses in shift %d on day %d: %d < %d.\n", a1, i, a , req[i][j]);
            else if (a > req[i][j])
                fprintf(output, "There are too many nurses in shift %d on day %d: %d > %d.\n", a1, i, a , req[i][j]);
        }
    }
    fclose(output);
}

/* ===================================================================================
   CASE E - GIANO'S ASSIGNMENT PROCEDURE (DMB Group 3)
   =================================================================================== */

/** One budget component: nurse type x line of work (the shift type is the first letter of the line) */
struct BudgetComponent
{
    int type;                   ///< nurse type (1 or 2)
    std::string line;           ///< line of work, e.g. "E1", "L6", "N3"
    char shift_type;            ///< 'E', 'L' or 'N'
    std::vector<int> pattern;   ///< 28-day pattern (codes as in the cyclic roster file: 0 = off, 1..3 = shift)
    double budget;              ///< required: number of lines (1 line = 1 full-time nurse)
    double assigned;            ///< filled so far: sum of the employment rates of the assigned nurses
};
std::vector<BudgetComponent> budget;

/**
 STEP 0. Decompose the FTE budget of Case D into a budget per nurse type, line of work and shift type.
 Reads data/input/Lines_dpt_X.txt: per line of work its name, shift type, weekly pattern Mon-Sun (7 codes)
 and the number of type 1 and type 2 nurses (from D_Output_CaseE). The 28-day pattern is the week repeated.
 Writes step0_budget/Budget_dpt_X.txt.
 */
void step0_budget()
{
    budget.clear();
    strcpy(filename, DIR_LINES);  strcat(filename, "Lines_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    input = fopen(filename, "r");
    if (input == NULL) { printf("Cannot open %s\n", filename); exit(1); }

    char line[10], shift_letter[4];
    int week[14], per_type[3];
    while (fscanf(input, "%9s %3s", line, shift_letter) == 2)
    {
        for (i = 0; i < CYCLE_LEN; i++)  fscanf(input, "%d", &week[i]);
        fscanf(input, "%d %d", &per_type[1], &per_type[2]);
        for (int t = 1; t <= 2; t++)
        {
            if (per_type[t] == 0) continue;
            BudgetComponent b;
            b.type = t;  b.line = line;  b.shift_type = shift_letter[0];
            for (i = 0; i < number_days; i++)  b.pattern.push_back(week[i % CYCLE_LEN]);
            b.budget = per_type[t];   ///< 1 line = 1 full-time nurse (employment rate 1.00)
            b.assigned = 0;
            budget.push_back(b);
        }
    }
    fclose(input);

    /// Output, sorted by type then line
    strcpy(filename, DIR_STEP0);  strcat(filename, "Budget_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, "w");
    fprintf(output, "type\tline\tshift\tbudget\n");
    double total[3] = {0, 0, 0};
    for (int t = 1; t <= 2; t++)
        for (size_t b = 0; b < budget.size(); b++)
            if (budget[b].type == t)
            {
                fprintf(output, "%d\t%s\t%c\t%.2f\n", t, budget[b].line.c_str(), budget[b].shift_type, budget[b].budget);
                total[t] += budget[b].budget;
            }
    fclose(output);
    printf("Department %s - step 0: %d budget components, type 1 = %.2f, type 2 = %.2f lines\n",
           department, (int) budget.size(), total[1], total[2]);
}

/** A current nurse with the cyclical preferences of Table 17 */
struct Nurse
{
    std::string number;         ///< personnel number
    double employment;          ///< employment rate (1.00 = full time)
    int type;                   ///< nurse type (1 or 2)
    std::string stipulation;    ///< text of Table 17 ("Cyclical preferences / Contract Stipulations")
    bool cannot[3];             ///< cannot work E / L / N
    bool no_weekend;            ///< "No weekend shifts"
    char prefers;               ///< preferred shift type 'E', 'L', 'N' or 0 (no preference)
    bool day_off[7];            ///< prefers this weekday off (0 = Monday ... 6 = Sunday)
    bool day_on[7];             ///< prefers to work this weekday
    int component;              ///< index of the assigned budget component, -1 = not assigned
    int score;                  ///< preference score of the assignment
};
std::vector<Nurse> nurses;

/** Penalties of STEP 1. 10 and 5 are given in the case; 1 per day is our choice ("small penalty"). */
const int PEN_CANNOT = 10, PEN_NOT_PREFERRED = 5, MAX_SCORE = 10;
int PEN_DAY = 1;   ///< our value for the "small penalty" per day conflict (case gives none); sensitivity: "penday=N" on the command line

int shift_index(char c) { return (c == 'E') ? 0 : (c == 'L') ? 1 : 2; }

/**
 Translate the Table 17 text of a nurse into the fields cannot / no_weekend / prefers / day_off / day_on.
 Stops the program on a text that is not in the list, so no stipulation is silently ignored.
 */
void parse_stipulation(Nurse &n)
{
    for (int s = 0; s < 3; s++)  n.cannot[s] = false;
    for (int d = 0; d < 7; d++)  { n.day_off[d] = false;  n.day_on[d] = false; }
    n.no_weekend = false;  n.prefers = 0;
    const std::string &t = n.stipulation;

    if      (t == "/" || t.empty())                                       { }
    else if (t == "No early shifts")                                      n.cannot[0] = true;
    else if (t == "Only late shifts")                                     { n.cannot[0] = true;  n.cannot[2] = true; }
    else if (t == "No weekend shifts")                                    n.no_weekend = true;
    else if (t == "Preference for early shifts")                          n.prefers = 'E';
    else if (t == "Preference for late shifts")                           n.prefers = 'L';
    else if (t == "Preference for night shifts")                          n.prefers = 'N';
    else if (t == "Preference for weekend day off")                       { n.day_off[5] = true;  n.day_off[6] = true; }
    else if (t == "Preference for weekend day on")                        { n.day_on[5] = true;   n.day_on[6] = true; }
    else if (t == "Preference Monday day off" || t == "Preference for Monday day off")  n.day_off[0] = true;
    else if (t == "Preference for Wednesday day off")                     n.day_off[2] = true;
    else if (t == "Preference Monday and Tuesday day off")                { n.day_off[0] = true;  n.day_off[1] = true; }
    else if (t == "Preference for Thursday and Friday day off")           { n.day_off[3] = true;  n.day_off[4] = true; }
    else if (t == "Preference for Tuesday day off, Thursday day on")      { n.day_off[1] = true;  n.day_on[3] = true; }
    else { printf("Unknown stipulation for %s: '%s'\n", n.number.c_str(), t.c_str());  exit(1); }
}

/** Read data/input/Nurse_char_dpt_X.txt: number, employment rate, type, Table 17 text (tab separated) */
void read_nurse_characteristics()
{
    nurses.clear();
    strcpy(filename, DIR_INPUT);  strcat(filename, "Nurse_char_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    input = fopen(filename, "r");
    if (input == NULL) { printf("Cannot open %s\n", filename); exit(1); }
    char buf[500];
    while (fgets(buf, sizeof(buf), input))
    {
        std::string row(buf);
        while (!row.empty() && (row.back() == '\n' || row.back() == '\r'))  row.pop_back();
        if (row.empty()) continue;
        std::vector<std::string> f;
        size_t pos = 0, tab;
        while ((tab = row.find('\t', pos)) != std::string::npos) { f.push_back(row.substr(pos, tab - pos));  pos = tab + 1; }
        f.push_back(row.substr(pos));
        Nurse n;
        n.number = f[0];  n.employment = atof(f[1].c_str());  n.type = atoi(f[2].c_str());
        n.stipulation = (f.size() > 3) ? f[3] : "";
        n.component = -1;  n.score = -1;
        parse_stipulation(n);
        nurses.push_back(n);
    }
    fclose(input);
}

/** Preference score of nurse n for budget component b (STEP 1 of Giano's procedure) */
int preference_score(const Nurse &n, const BudgetComponent &b)
{
    int score = 0;
    bool works[14], weekend_on = false;
    for (int d = 0; d < CYCLE_LEN; d++)
    {
        works[d] = (b.pattern[d] != 0);
        if (works[d] && d % 7 >= 5) weekend_on = true;
    }

    if (n.cannot[shift_index(b.shift_type)])                score += PEN_CANNOT;          ///< cannot work this shift type
    if (n.no_weekend && weekend_on)                         score += PEN_CANNOT;          ///< cannot work weekends (in any week of the cycle)
    if (n.prefers != 0 && n.prefers != b.shift_type)        score += PEN_NOT_PREFERRED;   ///< prefers another shift type
    int conflicts = 0;
    for (int d = 0; d < CYCLE_LEN; d++)
    {
        if (n.day_off[d % 7] && works[d])                   conflicts++;                  ///< works on a preferred day off
        if (n.day_on[d % 7] && !works[d])                   conflicts++;                  ///< free on a preferred working day
    }
    int weeks = CYCLE_LEN / 7;                                                            ///< 14-day cycle: conflicts per week, rounded up
    score += PEN_DAY * ((conflicts + weeks - 1) / weeks);
    return score;
}

/**
 STEP 1. Assign nurses to preferred schedules.
 Repeatedly take, over all open budget components, the pair (unassigned nurse of the same type, component)
 with the lowest preference score. A component is open as long as the sum of the employment rates assigned
 to it is below its budget. Pairs with a score above MAX_SCORE are not allowed.
 Ties:  fit_first = false (LITERAL): random among all pairs with the lowest score
        fit_first = true  (FIT):     random among the pairs with the lowest score where the nurse fits in the
                                     component without exceeding its budget; only if there is none, random among all
 Writes step1_preferences/Scores_dpt_X.txt (all scores), step1_preferences/Assignment_step1<suffix>_dpt_X.txt and one line in
 step1_preferences/Step1_comparison_dpt_X.txt.
 */
void step1_assign_preferred(bool fit_first, const char *variant, const char *suffix)
{
    read_nurse_characteristics();
    for (size_t b = 0; b < budget.size(); b++)  budget[b].assigned = 0;
    const double EPS = 1e-9;

    /// All scores, for checking by hand
    strcpy(filename, DIR_STEP1);  strcat(filename, "Scores_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, "w");
    fprintf(output, "nurse\ttype\temployment\tstipulation");
    for (size_t b = 0; b < budget.size(); b++)  fprintf(output, "\tT%d_%s", budget[b].type, budget[b].line.c_str());
    fprintf(output, "\n");
    for (size_t n = 0; n < nurses.size(); n++)
    {
        fprintf(output, "%s\t%d\t%.2f\t%s", nurses[n].number.c_str(), nurses[n].type, nurses[n].employment, nurses[n].stipulation.c_str());
        for (size_t b = 0; b < budget.size(); b++)
        {
            if (budget[b].type == nurses[n].type)  fprintf(output, "\t%d", preference_score(nurses[n], budget[b]));
            else                                   fprintf(output, "\t-");
        }
        fprintf(output, "\n");
    }
    fclose(output);

    /// Greedy assignment
    while (true)
    {
        int best = MAX_SCORE + 1;
        std::vector<std::pair<int, int> > ties;   ///< (nurse, component) with the best score
        for (size_t n = 0; n < nurses.size(); n++)
        {
            if (nurses[n].component != -1) continue;
            for (size_t b = 0; b < budget.size(); b++)
            {
                if (budget[b].type != nurses[n].type || budget[b].assigned >= budget[b].budget - EPS) continue;
                int sc = preference_score(nurses[n], budget[b]);
                if (sc < best) { best = sc;  ties.clear(); }
                if (sc == best) ties.push_back(std::make_pair((int) n, (int) b));
            }
        }
        if (ties.empty()) break;   ///< no open component with an eligible nurse left
        if (fit_first)
        {
            std::vector<std::pair<int, int> > fits;
            for (size_t p = 0; p < ties.size(); p++)
                if (budget[ties[p].second].assigned + nurses[ties[p].first].employment <= budget[ties[p].second].budget + EPS)
                    fits.push_back(ties[p]);
            if (!fits.empty())  ties = fits;
        }
        std::pair<int, int> pick = ties[rand() % ties.size()];
        nurses[pick.first].component = pick.second;
        nurses[pick.first].score = best;
        budget[pick.second].assigned += nurses[pick.first].employment;
    }

    /// Output
    strcpy(filename, DIR_STEP1);  strcat(filename, "Assignment_step1");  strcat(filename, suffix);  strcat(filename, "_dpt_");
    strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, "w");
    fprintf(output, "nurse\ttype\temployment\tstipulation\tline\tscore\n");
    int n_assigned = 0, total_score = 0;
    for (size_t n = 0; n < nurses.size(); n++)
    {
        const Nurse &x = nurses[n];
        if (x.component >= 0) { n_assigned++;  total_score += x.score; }
        fprintf(output, "%s\t%d\t%.2f\t%s\t%s\t%s\n", x.number.c_str(), x.type, x.employment, x.stipulation.c_str(),
                (x.component >= 0) ? budget[x.component].line.c_str() : "-",
                (x.component >= 0) ? std::to_string(x.score).c_str() : "-");
    }
    fprintf(output, "\ntype\tline\tbudget\tassigned\topen\n");
    double open_total[3] = {0, 0, 0}, over_total[3] = {0, 0, 0};
    for (int t = 1; t <= 2; t++)
        for (size_t b = 0; b < budget.size(); b++)
            if (budget[b].type == t)
            {
                double open = budget[b].budget - budget[b].assigned;
                fprintf(output, "%d\t%s\t%.2f\t%.2f\t%.2f\n", t, budget[b].line.c_str(), budget[b].budget, budget[b].assigned, open);
                if (open > EPS) open_total[t] += open;  else over_total[t] -= open;
            }
    fclose(output);
    printf("Department %s - step 1 %-7s: %d of %d nurses assigned (total score %d); open: type 1 = %.2f, type 2 = %.2f; "
           "above budget: type 1 = %.2f, type 2 = %.2f\n", department, variant, n_assigned, (int) nurses.size(), total_score,
           open_total[1], open_total[2], over_total[1], over_total[2]);

    /// Comparison of the variants (one line per variant)
    strcpy(filename, DIR_STEP1);  strcat(filename, "Step1_comparison_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, fit_first ? "a" : "w");
    if (!fit_first)
        fprintf(output, "variant\tassigned\tnurses\ttotal_score\topen_type1\topen_type2\tabove_type1\tabove_type2\n");
    fprintf(output, "%s\t%d\t%d\t%d\t%.2f\t%.2f\t%.2f\t%.2f\n", variant, n_assigned, (int) nurses.size(), total_score,
            open_total[1], open_total[2], over_total[1], over_total[2]);
    fclose(output);
}

/**
 STEP 2. Satisfy each required budget component by assigning the remaining nurses to schedules.
 Same greedy rule as step 1 but without the maximum score. Returns the number of nurses assigned in this step.
 */
int step2_assign_remaining()
{
    const double EPS = 1e-9;
    int count = 0;
    while (true)
    {
        int best_n = -1, best_b = -1, best = 1000000;
        for (size_t n = 0; n < nurses.size(); n++)
        {
            if (nurses[n].component != -1) continue;
            for (size_t b = 0; b < budget.size(); b++)
            {
                if (budget[b].type != nurses[n].type || budget[b].assigned >= budget[b].budget - EPS) continue;
                int sc = preference_score(nurses[n], budget[b]);
                if (sc < best) { best = sc;  best_n = (int) n;  best_b = (int) b; }
            }
        }
        if (best_n == -1) break;
        nurses[best_n].component = best_b;  nurses[best_n].score = best;
        budget[best_b].assigned += nurses[best_n].employment;
        count++;
    }
    int left = 0;
    for (size_t n = 0; n < nurses.size(); n++)  if (nurses[n].component == -1) left++;
    printf("Department %s - step 2        : %d nurses assigned, %d nurses left without a line\n", department, count, left);
    if (left > 0)
    {
        /// Staff above budget: the case fires the nurses with the highest average aversion (Table 20).
        /// This does not occur with our Case D budget; stop instead of silently continuing.
        printf("Staff above budget in department %s: firing rule not implemented\n", department);
        exit(1);
    }
    return count;
}

/** A hired nurse */
struct Hire { std::string number; int type; double employment; int component; };
std::vector<Hire> chosen_hires;   ///< hires of the chosen step-3 variant

/**
 STEP 3. Hire nurses for the budget that is still open after step 2.
 variant 0 = LITERAL, 1 = CONTRACT (chosen), 2 = ROUND (see the header of this file).
 The budget itself is not changed; the hires are returned. Personnel numbers continue the department's numbering:
 30<type><department><next number>, e.g. 301A033.
 */
std::vector<Hire> step3_hire(int variant)
{
    const double EPS = 1e-9;
    const double rates[3] = {0.50, 0.75, 1.00};   ///< employment rates that occur in Table 17
    std::vector<Hire> hires;

    int next = 0;   ///< highest existing sequence number in the department
    for (size_t n = 0; n < nurses.size(); n++)
    {
        int seq = atoi(nurses[n].number.substr(4).c_str());
        if (seq > next) next = seq;
    }

    for (int t = 1; t <= 2; t++)
        for (size_t b = 0; b < budget.size(); b++)
        {
            if (budget[b].type != t) continue;
            double open = budget[b].budget - budget[b].assigned;
            if (open <= EPS) continue;
            std::vector<double> add;
            if (variant == 0)        ///< LITERAL: full-time until satisfied
                for (double filled = 0; filled < open - EPS; filled += 1.0)  add.push_back(1.0);
            else if (variant == 1)   ///< CONTRACT: full-time places + smallest covering part-time rate
            {
                int full = (int) floor(open + EPS);
                for (int f = 0; f < full; f++)  add.push_back(1.0);
                double rest = open - full;
                if (rest > EPS)
                    for (int r = 0; r < 3; r++)
                        if (rates[r] >= rest - EPS) { add.push_back(rates[r]);  break; }
            }
            else                     ///< ROUND: full-time where at least 0.50 is open
            {
                int n_hire = (int) floor(open + 0.5 + EPS);
                for (int f = 0; f < n_hire; f++)  add.push_back(1.0);
            }
            for (size_t a = 0; a < add.size(); a++)
            {
                char num[32];
                snprintf(num, sizeof(num), "30%d%s%03d", t, department, ++next);
                Hire h;  h.number = num;  h.type = t;  h.employment = add[a];  h.component = (int) b;
                hires.push_back(h);
            }
        }
    return hires;
}

/**
 STEP 3 PLAN (our advice, DMB Group 3). The number of hires does not come from Giano's budget but from the integrated
 model (scripts/exact_roster.py, write_hire_plan): current staff + as few hires as possible such that the minimum
 coverage + 25% buffer and 2 type 1 nurses per shift can be met. File step3_hiring/Hire_plan_dpt_X.txt, one line per
 hire: "type employment". Each hire (largest contract first) gets the open line of her type with the most open budget
 (ties: first line), so the lines that stay open are spread over the shifts. If no line of her type is open, she gets
 the line of her type that is least over budget. The vertical approach (step 5) then closes the remaining gaps.
 */
std::vector<Hire> step3_plan()
{
    std::vector<Hire> hires;
    strcpy(filename, DIR_STEP3);  strcat(filename, "Hire_plan_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    FILE *f = fopen(filename, "r");
    if (f == NULL) { printf("Cannot open %s (run write_hire_plan in scripts/exact_roster.py first)\n", filename);  exit(1); }
    std::vector<std::pair<int, double> > plan;
    int t;  double e;
    while (fscanf(f, "%d %lf", &t, &e) == 2)  plan.push_back(std::make_pair(t, e));
    fclose(f);
    std::stable_sort(plan.begin(), plan.end(), [](const std::pair<int, double> &x, const std::pair<int, double> &y)
                     { return x.second > y.second; });

    int next = 0;
    for (size_t n = 0; n < nurses.size(); n++)
    {
        int seq = atoi(nurses[n].number.substr(4).c_str());
        if (seq > next) next = seq;
    }
    std::vector<double> filled(budget.size());
    for (size_t b = 0; b < budget.size(); b++)  filled[b] = budget[b].assigned;
    for (size_t h = 0; h < plan.size(); h++)
    {
        int best = -1;
        for (size_t b = 0; b < budget.size(); b++)
            if (budget[b].type == plan[h].first &&
                (best < 0 || budget[b].budget - filled[b] > budget[best].budget - filled[best] + 1e-9))  best = (int) b;
        if (best < 0) { printf("No line of type %d in department %s\n", plan[h].first, department);  exit(1); }
        filled[best] += plan[h].second;
        char num[32];
        snprintf(num, sizeof(num), "30%d%s%03d", plan[h].first, department, ++next);
        Hire x;  x.number = num;  x.type = plan[h].first;  x.employment = plan[h].second;  x.component = best;
        hires.push_back(x);
    }
    return hires;
}

/**
 Run the three variants of step 3, write the hires of each variant and a comparison, and write the final
 assignment (current nurses + hires of the chosen variant) to step3_hiring/Assignment_final_dpt_X.txt.
 */
void step3_compare_and_write(bool use_plan)
{
    const char *names[4] = {"LITERAL", "CONTRACT", "ROUND", "PLAN"};
    const char *suffix[4] = {"_literal", "_contract", "_round", "_plan"};
    const double EPS = 1e-9;
    const int CHOSEN = use_plan ? 3 : 1;
    const int n_variants = use_plan ? 4 : 3;

    strcpy(filename, DIR_STEP3);  strcat(filename, "Step3_comparison_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    FILE *cmp = fopen(filename, "w");
    fprintf(cmp, "variant\thires\thired_FTE\topen_FTE\tabove_budget\tbelow_budget\tcomponents_short\n");

    double open_total = 0;
    for (size_t b = 0; b < budget.size(); b++)  if (budget[b].budget - budget[b].assigned > EPS)  open_total += budget[b].budget - budget[b].assigned;

    chosen_hires.clear();
    for (int v = 0; v < n_variants; v++)
    {
        std::vector<Hire> hires = (v == 3) ? step3_plan() : step3_hire(v);
        std::vector<double> filled(budget.size());
        for (size_t b = 0; b < budget.size(); b++)  filled[b] = budget[b].assigned;
        double fte = 0;
        for (size_t h = 0; h < hires.size(); h++) { filled[hires[h].component] += hires[h].employment;  fte += hires[h].employment; }
        double above = 0, below = 0;  int short_count = 0;
        for (size_t b = 0; b < budget.size(); b++)
        {
            double diff = filled[b] - budget[b].budget;
            if (diff > EPS) above += diff;
            if (diff < -EPS) { below -= diff;  short_count++; }
        }
        fprintf(cmp, "%s\t%d\t%.2f\t%.2f\t%.2f\t%.2f\t%d\n", names[v], (int) hires.size(), fte, open_total, above, below, short_count);
        printf("Department %s - step 3 %-8s: %3d hires = %6.2f FTE for %6.2f open; above budget %5.2f, below budget %5.2f\n",
               department, names[v], (int) hires.size(), fte, open_total, above, below);

        strcpy(filename, DIR_STEP3);  strcat(filename, "Hires_step3");  strcat(filename, suffix[v]);  strcat(filename, "_dpt_");
        strcat(filename, department);  strcat(filename, ".txt");
        output = fopen(filename, "w");
        fprintf(output, "nurse\ttype\temployment\tline\n");
        for (size_t h = 0; h < hires.size(); h++)
            fprintf(output, "%s\t%d\t%.2f\t%s\n", hires[h].number.c_str(), hires[h].type, hires[h].employment, budget[hires[h].component].line.c_str());
        fclose(output);
        if (v == CHOSEN) chosen_hires = hires;
    }
    fclose(cmp);

    /// Final assignment: current nurses (steps 1-2) + hires of the chosen variant
    strcpy(filename, DIR_STEP3);  strcat(filename, "Assignment_final_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, "w");
    fprintf(output, "nurse\ttype\temployment\tline\tstatus\n");
    for (size_t n = 0; n < nurses.size(); n++)
        fprintf(output, "%s\t%d\t%.2f\t%s\tcurrent\n", nurses[n].number.c_str(), nurses[n].type, nurses[n].employment,
                budget[nurses[n].component].line.c_str());
    for (size_t h = 0; h < chosen_hires.size(); h++)
        fprintf(output, "%s\t%d\t%.2f\t%s\thired\n", chosen_hires[h].number.c_str(), chosen_hires[h].type, chosen_hires[h].employment,
                budget[chosen_hires[h].component].line.c_str());
    fclose(output);
}

/**
 STEP 4. Write the input of the monthly roster in the template format, one row per nurse in the same order:
   step4_template_input/Personnel_dpt_X.txt      number, 28 x 5 preferences (Table 20; 5 everywhere for hired nurses), employment, type
   step4_template_input/Cyclic_roster_dpt_X.txt  number of nurses, then the 28-day pattern of each nurse's line
 */
void step4_write_template_input()
{
    /// Table 20 preferences of the current nurses (data/input/Nurses_dpt_X.txt, written by make_inputs.py)
    std::map<std::string, std::vector<int> > prefs;
    strcpy(filename, DIR_INPUT);  strcat(filename, "Nurses_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    input = fopen(filename, "r");
    if (input == NULL) { printf("Cannot open %s\n", filename); exit(1); }
    char num[32];  float emp;  int type;
    while (fscanf(input, "%31s", num) == 1)
    {
        std::vector<int> p(5 * number_days);
        for (int q = 0; q < 5 * number_days; q++)  fscanf(input, "%d", &p[q]);
        fscanf(input, "%f %d", &emp, &type);
        prefs[num] = p;
    }
    fclose(input);

    /// Rows: current nurses (steps 1-2), then hires (step 3)
    struct Row { std::string number; double employment; int type; int component; bool hired; };
    std::vector<Row> rows;
    for (size_t n = 0; n < nurses.size(); n++)
    {
        Row r = { nurses[n].number, nurses[n].employment, nurses[n].type, nurses[n].component, false };
        if (prefs.find(r.number) == prefs.end()) { printf("No preferences for %s\n", r.number.c_str()); exit(1); }
        rows.push_back(r);
    }
    for (size_t h = 0; h < chosen_hires.size(); h++)
    {
        Row r = { chosen_hires[h].number, chosen_hires[h].employment, chosen_hires[h].type, chosen_hires[h].component, true };
        rows.push_back(r);
    }
    if ((int) rows.size() > NURSES) { printf("More than %d nurses in department %s\n", NURSES, department); exit(1); }

    strcpy(filename, DIR_STEP4);  strcat(filename, "Personnel_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, "w");
    for (size_t r = 0; r < rows.size(); r++)
    {
        fprintf(output, "%s", rows[r].number.c_str());
        for (int q = 0; q < 5 * number_days; q++)
            fprintf(output, "\t%d", rows[r].hired ? 5 : prefs[rows[r].number][q]);
        fprintf(output, "\t%.2f\t%d\n", rows[r].employment, rows[r].type);
    }
    fclose(output);

    strcpy(filename, DIR_STEP4);  strcat(filename, "Cyclic_roster_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, "w");
    fprintf(output, "%d\n", (int) rows.size());
    for (size_t r = 0; r < rows.size(); r++)
    {
        const std::vector<int> &pat = budget[rows[r].component].pattern;
        for (i = 0; i < number_days; i++)  fprintf(output, "%d%s", pat[i], (i + 1 < number_days) ? "\t" : "\n");
    }
    fclose(output);
    printf("Department %s - step 4        : Personnel and Cyclic_roster written for %d nurses (%d current, %d hired)\n",
           department, (int) rows.size(), (int) nurses.size(), (int) chosen_hires.size());
}

/**
 Write your own procedure to construct a monthly nurse roster
 */
/* ===================================================================================
   CASE E - STEP 5: MONTHLY ROSTER WITH THE VERTICAL ROSTERING APPROACH OF THE HOSPITAL (DMB Group 3)
   Case text 6.2, steps 1-6, plus Annabelle's improvement track (extra days off of part-time nurses are
   scheduled in the monthly roster, not in the cyclic roster).
   Algorithm encoding: 0 = early, 1 = day (not used), 2 = late, 3 = night, 4 = day off.
   Requirement req[][] = MINIMUM coverage (Case C); Shift_system_dpt_X.txt holds it.
   Hard rules when adding a shift: available (preference < 100), one shift per day, rest time, max 6 consecutive
   working days, max assignments. Hard rules when removing a shift: min assignments, minimum type 1 nurses.
   =================================================================================== */

const int FREE = 4, EARLY = 0, LATE = 2, NIGHT = 3;
const int TYPE1_MIN = 1;   ///< minimum type 1 nurses per shift before buffer (Case D: 1 before, 2 after the buffer)
bool REST_11H = true;       ///< base (group decision 21/11): also no early after a late (late ends 24:00, early starts 06:00 =
                            ///< 6 h rest; Belgian law KB 12/06/1987 requires 11 h). Sensitivity "rest6": case text only.
int changes_leave, changes_parttime, changes_removed, changes_added;   ///< counters for the summary

bool is_weekend(int d) { return (d % 7 == 5) || (d % 7 == 6); }       ///< day 0 = Monday (weekend = 7: first Sunday on day 7)
bool works(int n, int d) { return monthly_roster[n][d] != FREE; }

int assignments(int n)
{
    int c = 0;
    for (int d = 0; d < number_days; d++)  if (works(n, d)) c++;
    return c;
}

int scheduled_on(int d, int s, int type = -1)   ///< type -1 = all nurses, 0 = type 1, 1 = type 2
{
    int c = 0;
    for (int n = 0; n < number_nurses; n++)
        if (monthly_roster[n][d] == s && (type < 0 || nurse_type[n] == type)) c++;
    return c;
}

/** Rest time between shift a on day d and shift b on day d+1 */
bool succession_ok(int a, int b)
{
    if (a == NIGHT && (b == EARLY || b == LATE)) return false;   ///< case: no early or late after a night
    if (REST_11H && a == LATE && b == EARLY) return false;       ///< late ends 24:00, early starts 06:00
    return true;
}

/** Can nurse n work shift s on day d without breaking a hard rule? */
bool can_add(int n, int d, int s)
{
    if (works(n, d) || pref[n][d][s] >= 100) return false;
    if (assignments(n) >= max_ass[n]) return false;
    if (d > 0 && works(n, d - 1) && !succession_ok(monthly_roster[n][d - 1], s)) return false;
    if (d + 1 < number_days && works(n, d + 1) && !succession_ok(s, monthly_roster[n][d + 1])) return false;
    int run = 1;   ///< length of the working stretch that day d would join
    for (int e = d - 1; e >= 0 && works(n, e); e--) run++;
    for (int e = d + 1; e < number_days && works(n, e); e++) run++;
    return run <= max_cons_wrk[n];
}

/** Can the shift of nurse n on day d be removed without breaking a hard rule? */
bool can_remove(int n, int d)
{
    if (!works(n, d) || assignments(n) <= min_ass[n]) return false;
    int s = monthly_roster[n][d];
    if (nurse_type[n] == 0 && scheduled_on(d, s, 0) <= TYPE1_MIN) return false;
    return true;
}

/** Pick one element at random among the candidates with the best (lowest) key */
int pick(const std::vector<std::pair<int, int> > &cand)   ///< (key, nurse)
{
    int best = 1000000;
    for (size_t c = 0; c < cand.size(); c++)  if (cand[c].first < best) best = cand[c].first;
    std::vector<int> ties;
    for (size_t c = 0; c < cand.size(); c++)  if (cand[c].first == best) ties.push_back(cand[c].second);
    return ties[rand() % ties.size()];
}

/** Vertical step for one shift on one day: remove or add nurses until the minimum coverage is met (case step 3) */
void check_staffing(int d, int s)
{
    while (scheduled_on(d, s) > req[d][s])   ///< too many: keep the nurses with the best working preferences
    {
        std::vector<std::pair<int, int> > cand;
        for (int n = 0; n < number_nurses; n++)
            if (monthly_roster[n][d] == s && can_remove(n, d))  cand.push_back(std::make_pair(-pref[n][d][s], n));
        if (cand.empty()) break;
        monthly_roster[pick(cand)][d] = FREE;
        changes_removed++;
    }
    while (scheduled_on(d, s) < req[d][s])   ///< too few: assign the nurses with the worst days-off preferences
    {
        std::vector<std::pair<int, int> > cand;
        for (int n = 0; n < number_nurses; n++)
            if (can_add(n, d, s))  cand.push_back(std::make_pair(-pref[n][d][FREE], n));
        if (cand.empty()) break;
        monthly_roster[pick(cand)][d] = s;
        changes_added++;
    }
}

void procedure()
{
    changes_leave = changes_parttime = changes_removed = changes_added = 0;

    /// Step 1. Start from the cyclic nurse roster
    for (int n = 0; n < number_nurses; n++)
        for (int d = 0; d < number_days; d++)  monthly_roster[n][d] = cyclic_roster[n][d];

    /// Step 2. Leave days are always granted (preference 100 for the scheduled shift)
    for (int n = 0; n < number_nurses; n++)
        for (int d = 0; d < number_days; d++)
            if (works(n, d) && pref[n][d][monthly_roster[n][d]] >= 100) { monthly_roster[n][d] = FREE;  changes_leave++; }

    /// Annabelle: extra days off of part-time nurses. Remove shifts until the maximum number of assignments,
    /// on the day/shift with the largest surplus above the minimum; ties: the shift the nurse likes least.
    for (int n = 0; n < number_nurses; n++)
        while (assignments(n) > max_ass[n])
        {
            int best_d = -1, best_key = -1000000;
            for (int d = 0; d < number_days; d++)
            {
                if (!works(n, d)) continue;
                int s = monthly_roster[n][d];
                if (nurse_type[n] == 0 && scheduled_on(d, s, 0) <= TYPE1_MIN) continue;
                int key = 1000 * (scheduled_on(d, s) - req[d][s]) + pref[n][d][s] - pref[n][d][FREE];
                if (key > best_key) { best_key = key;  best_d = d; }
            }
            if (best_d < 0) break;
            monthly_roster[n][best_d] = FREE;  changes_parttime++;
        }

    /// Steps 3-6. Check the staffing in the order of the case
    for (int d = 0; d < number_days; d++)  if (is_weekend(d))  check_staffing(d, NIGHT);     ///< 3. weekend nights
    for (int d = 0; d < number_days; d++)  if (!is_weekend(d)) check_staffing(d, NIGHT);     ///< 4. other nights
    for (int d = 0; d < number_days; d++)  if (is_weekend(d))  { check_staffing(d, EARLY);  check_staffing(d, LATE); }   ///< 5.
    for (int d = 0; d < number_days; d++)  if (!is_weekend(d)) { check_staffing(d, EARLY);  check_staffing(d, LATE); }   ///< 6.

    printf("Department %s - step 5 vertical: %d shifts removed for leave, %d for part-time contracts, "
           "%d removed (too many), %d added (too few)\n", department, changes_leave, changes_parttime, changes_removed, changes_added);
}

/* ===================================================================================
   CASE E - STEP 6: IMPROVEMENT WITH A HORIZONTAL PHASE AND A VERTICAL EXCHANGE (DMB Group 3)
   Case text 6.4: "the horizontal phase considers the individual weekly schedule of a single nurse,
   the vertical exchange phase consists of swapping assignments between nurses", taking all quality
   measures into account. Quality = penalty costs of table 9.18 (exhibit 5):
     minimum coverage 100 per missing nurse (kept hard), wishes 1-9 and leave 100 (Table 20 scores),
     surplus above the minimum 20 per nurse, fairness 5 per shift away from 16 x employment rate (36 h/week),
     compliance with the cyclical roster: "to be decided" -> LAMBDA per day that differs (command line).
   Moves (first improvement, repeated until no move improves):
     H1  one nurse, one day: other shift or day off / work instead of day off
     H2  one nurse: move a working day to a day off (same or other shift)
     V   one day, two nurses: swap their assignments
   Every move keeps all hard rules of step 5 (availability, rest (incl. 11 h), max 6 days in a row, 12-16 shifts,
   minimum coverage, minimum type 1).
   =================================================================================== */

const double W_SURPLUS = 20.0, W_FAIR = 5.0;   ///< table 9.18
double POSTULATED = WEEK_HOURS * 4 / 9;          ///< postulated shifts per 28 days for a full-time nurse: 16 shifts of 9 h (36 h)
double LAMBDA = 1.0;                            ///< compliance with the cyclical roster ("to be decided")
int cnt[DAYS][SHIFTS], cnt1[DAYS][SHIFTS];      ///< scheduled nurses / type 1 nurses per day and shift

void recount()
{
    for (int d = 0; d < number_days; d++)  for (int s = 0; s < SHIFTS; s++) { cnt[d][s] = 0;  cnt1[d][s] = 0; }
    for (int n = 0; n < number_nurses; n++)
        for (int d = 0; d < number_days; d++)
        {
            cnt[d][monthly_roster[n][d]]++;
            if (nurse_type[n] == 0) cnt1[d][monthly_roster[n][d]]++;
        }
}

void set_code(int n, int d, int c)
{
    int o = monthly_roster[n][d];
    cnt[d][o]--;  cnt[d][c]++;
    if (nurse_type[n] == 0) { cnt1[d][o]--;  cnt1[d][c]++; }
    monthly_roster[n][d] = c;
}

/** Penalty of one nurse: preferences (incl. leave 100) + compliance + fairness */
double nurse_penalty(int n)
{
    double p = 0;  int work = 0, dev = 0;
    for (int d = 0; d < number_days; d++)
    {
        p += pref[n][d][monthly_roster[n][d]];
        if (works(n, d)) work++;
        if (monthly_roster[n][d] != cyclic_roster[n][d]) dev++;
    }
    return p + LAMBDA * dev + W_FAIR * fabs(work - POSTULATED * nurse_percent_employment[n]);
}

double surplus_penalty(int d)
{
    double p = 0;
    for (int s = 0; s < 4; s++)  if (s != 1 && cnt[d][s] > req[d][s])  p += W_SURPLUS * (cnt[d][s] - req[d][s]);
    return p;
}

/** Hard rules for one nurse except the number of assignments: availability, rest time, max consecutive days */
bool nurse_ok_rules(int n)
{
    int run = 0;
    for (int d = 0; d < number_days; d++)
    {
        int c = monthly_roster[n][d];
        if (c != FREE)
        {
            if (pref[n][d][c] >= 100) return false;
            run++;
            if (run > max_cons_wrk[n]) return false;
            if (d + 1 < number_days && works(n, d + 1) && !succession_ok(c, monthly_roster[n][d + 1])) return false;
        }
        else run = 0;
    }
    return true;
}

/** All hard rules for one nurse */
bool nurse_ok(int n)
{
    int work = 0, run = 0;
    for (int d = 0; d < number_days; d++)
    {
        int c = monthly_roster[n][d];
        if (c != FREE)
        {
            if (pref[n][d][c] >= 100) return false;
            work++;  run++;
            if (run > max_cons_wrk[n]) return false;
            if (d + 1 < number_days && works(n, d + 1) && !succession_ok(c, monthly_roster[n][d + 1])) return false;
        }
        else run = 0;
    }
    return work >= min_ass[n] && work <= max_ass[n];
}

bool day_ok(int d)
{
    for (int s = 0; s < 4; s++)
    {
        if (s == 1) continue;
        if (cnt[d][s] < req[d][s] || cnt1[d][s] < TYPE1_MIN) return false;
    }
    return true;
}

double total_penalty(double *pref_part, double *surplus_part, double *dev_part, double *fair_part)
{
    *pref_part = *surplus_part = *dev_part = *fair_part = 0;
    for (int n = 0; n < number_nurses; n++)
    {
        int work = 0;
        for (int d = 0; d < number_days; d++)
        {
            *pref_part += pref[n][d][monthly_roster[n][d]];
            if (works(n, d)) work++;
            if (monthly_roster[n][d] != cyclic_roster[n][d]) *dev_part += 1;
        }
        *fair_part += fabs(work - POSTULATED * nurse_percent_employment[n]);
    }
    for (int d = 0; d < number_days; d++)  *surplus_part += surplus_penalty(d) / W_SURPLUS;
    return *pref_part + W_SURPLUS * *surplus_part + LAMBDA * *dev_part + W_FAIR * *fair_part;
}

/** Try a set of (nurse, day, new code) changes; keep them if feasible and the penalty drops */
bool try_move(const std::vector<std::vector<int> > &mv)
{
    std::vector<int> nurses_hit, days_hit;
    for (size_t k = 0; k < mv.size(); k++)
    {
        if (std::find(nurses_hit.begin(), nurses_hit.end(), mv[k][0]) == nurses_hit.end()) nurses_hit.push_back(mv[k][0]);
        if (std::find(days_hit.begin(), days_hit.end(), mv[k][1]) == days_hit.end()) days_hit.push_back(mv[k][1]);
    }
    double before = 0, after = 0;
    for (size_t k = 0; k < nurses_hit.size(); k++) before += nurse_penalty(nurses_hit[k]);
    for (size_t k = 0; k < days_hit.size(); k++)   before += surplus_penalty(days_hit[k]);
    std::vector<int> old_work(nurses_hit.size());
    std::vector<std::vector<int> > old_cov(days_hit.size(), std::vector<int>(8));
    for (size_t k = 0; k < nurses_hit.size(); k++) old_work[k] = assignments(nurses_hit[k]);
    for (size_t k = 0; k < days_hit.size(); k++)
        for (int s = 0; s < 4; s++) { old_cov[k][s] = cnt[days_hit[k]][s];  old_cov[k][4 + s] = cnt1[days_hit[k]][s]; }
    std::vector<int> old(mv.size());
    for (size_t k = 0; k < mv.size(); k++) { old[k] = monthly_roster[mv[k][0]][mv[k][1]];  set_code(mv[k][0], mv[k][1], mv[k][2]); }
    bool ok = true;
    /// A rule that was already broken before the move (e.g. after granting leave) may not get worse
    for (size_t k = 0; k < days_hit.size() && ok; k++)
        for (int s = 0; s < 4 && ok; s++)
        {
            if (s == 1) continue;
            int d = days_hit[k];
            ok = (cnt[d][s] >= req[d][s] || cnt[d][s] >= old_cov[k][s]) && (cnt1[d][s] >= TYPE1_MIN || cnt1[d][s] >= old_cov[k][4 + s]);
        }
    for (size_t k = 0; k < nurses_hit.size() && ok; k++)
    {
        int n = nurses_hit[k], w = assignments(n);
        ok = nurse_ok_rules(n) && w <= max_ass[n] && (w >= min_ass[n] || w >= old_work[k]);
    }
    if (ok)
    {
        for (size_t k = 0; k < nurses_hit.size(); k++) after += nurse_penalty(nurses_hit[k]);
        for (size_t k = 0; k < days_hit.size(); k++)   after += surplus_penalty(days_hit[k]);
        if (after < before - 1e-9) return true;
    }
    for (int k = (int) mv.size() - 1; k >= 0; k--)  set_code(mv[k][0], mv[k][1], old[k]);
    return false;
}

void step6_improve()
{
    const int codes[4] = {EARLY, LATE, NIGHT, FREE};
    recount();
    double a, b, c, e;
    double start = total_penalty(&a, &b, &c, &e);
    int moves_h = 0, moves_v = 0, passes = 0, repaired = 0;

    /// Repair: the vertical approach can leave nurses below their minimum number of shifts (12 x rate, hard rule).
    /// Add the cheapest feasible shift (in table 9.18 penalty) until the minimum is reached.
    for (int n = 0; n < number_nurses; n++)
        while (assignments(n) < min_ass[n])
        {
            int best_d = -1, best_c = -1;  double best = 1e18;
            for (int d = 0; d < number_days; d++)
            {
                if (works(n, d)) continue;
                for (int k = 0; k < 3; k++)
                {
                    double before = nurse_penalty(n) + surplus_penalty(d);
                    set_code(n, d, codes[k]);
                    if (nurse_ok_rules(n))
                    {
                        double delta = nurse_penalty(n) + surplus_penalty(d) - before;
                        if (delta < best) { best = delta;  best_d = d;  best_c = codes[k]; }
                    }
                    set_code(n, d, FREE);
                }
            }
            if (best_d < 0)   ///< no single shift fits (e.g. a nurse with many leave days): also change a neighbouring shift
            {
                int best_e = -1, best_ce = -1;
                for (int d = 0; d < number_days; d++)
                {
                    if (works(n, d)) continue;
                    for (int e = d - 1; e <= d + 1; e += 2)
                    {
                        if (e < 0 || e >= number_days || !works(n, e)) continue;
                        int old_e = monthly_roster[n][e];
                        for (int k = 0; k < 3; k++)
                            for (int ke = 0; ke < 3; ke++)
                            {
                                if (codes[ke] == old_e) continue;
                                double before = nurse_penalty(n) + surplus_penalty(d) + surplus_penalty(e);
                                set_code(n, d, codes[k]);  set_code(n, e, codes[ke]);
                                if (nurse_ok_rules(n) && day_ok(e))
                                {
                                    double delta = nurse_penalty(n) + surplus_penalty(d) + surplus_penalty(e) - before;
                                    if (delta < best) { best = delta;  best_d = d;  best_c = codes[k];  best_e = e;  best_ce = codes[ke]; }
                                }
                                set_code(n, e, old_e);  set_code(n, d, FREE);
                            }
                    }
                }
                if (best_d < 0) break;
                set_code(n, best_e, best_ce);
            }
            set_code(n, best_d, best_c);  repaired++;
        }

    /// Repair: the vertical approach only counts nurses, not the skill mix. Where a shift has fewer type 1 nurses
    /// than the minimum, add the cheapest feasible type 1 nurse (who is off that day).
    for (int d = 0; d < number_days; d++)
        for (int k = 0; k < 3; k++)
            while (cnt1[d][codes[k]] < TYPE1_MIN)
            {
                int best_n = -1;  double best = 1e18;
                for (int n = 0; n < number_nurses; n++)
                {
                    if (nurse_type[n] != 0 || works(n, d) || assignments(n) >= max_ass[n]) continue;
                    double before = nurse_penalty(n) + surplus_penalty(d);
                    set_code(n, d, codes[k]);
                    if (nurse_ok_rules(n))
                    {
                        double delta = nurse_penalty(n) + surplus_penalty(d) - before;
                        if (delta < best) { best = delta;  best_n = n; }
                    }
                    set_code(n, d, FREE);
                }
                if (best_n < 0) break;
                set_code(best_n, d, codes[k]);  repaired++;
            }

    std::vector<int> order(number_nurses);
    for (int n = 0; n < number_nurses; n++) order[n] = n;
    bool improved = true;
    while (improved && passes < 100)
    {
        improved = false;  passes++;
        for (int n = number_nurses - 1; n > 0; n--) std::swap(order[n], order[rand() % (n + 1)]);
        /// Horizontal phase: the schedule of one nurse at a time
        for (int oi = 0; oi < number_nurses; oi++)
        {
            int n = order[oi];
            for (int d = 0; d < number_days; d++)
                for (int k = 0; k < 4; k++)
                    if (codes[k] != monthly_roster[n][d] && try_move({{n, d, codes[k]}})) { moves_h++;  improved = true; }
            for (int d1 = 0; d1 < number_days; d1++)
            {
                if (!works(n, d1)) continue;
                for (int d2 = 0; d2 < number_days; d2++)
                {
                    if (works(n, d2) || !works(n, d1)) continue;
                    for (int k = 0; k < 3; k++)
                        if (try_move({{n, d1, FREE}, {n, d2, codes[k]}})) { moves_h++;  improved = true;  break; }
                }
            }
        }
        /// Vertical exchange: swap the assignments of two nurses on the same day
        for (int d = 0; d < number_days; d++)
            for (int n1 = 0; n1 < number_nurses; n1++)
                for (int n2 = n1 + 1; n2 < number_nurses; n2++)
                {
                    int c1 = monthly_roster[n1][d], c2 = monthly_roster[n2][d];
                    if (c1 != c2 && try_move({{n1, d, c2}, {n2, d, c1}})) { moves_v++;  improved = true; }
                }
    }
    double end = total_penalty(&a, &b, &c, &e);
    printf("Department %s - step 6 (lambda %.1f): penalty %.0f -> %.0f; %d shifts added (minimum shifts / type 1), "
           "%d passes (%d horizontal, %d vertical moves)\n", department, LAMBDA, start, end, repaired, passes, moves_h, moves_v);

    strcpy(filename, DIR_STEP6);  strcat(filename, "Penalty_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, "w");
    fprintf(output, "component\tamount\tweight\tpenalty\n");
    fprintf(output, "preferences incl. leave (Table 20)\t%.0f\t1\t%.0f\n", a, a);
    fprintf(output, "surplus nurses above minimum\t%.0f\t%.0f\t%.0f\n", b, W_SURPLUS, W_SURPLUS * b);
    fprintf(output, "days differing from cyclic roster\t%.0f\t%.1f\t%.1f\n", c, LAMBDA, LAMBDA * c);
    fprintf(output, "fairness |shifts - %.1f x rate|\t%.2f\t%.0f\t%.1f\n", POSTULATED, e, W_FAIR, W_FAIR * e);
    fprintf(output, "total\t\t\t%.1f\n", end);
    fclose(output);
}

void add_nurse_to_day_shift(int nurseID,int dayID,int shiftID)
{
    /** PAY ATTENTION: use the shift encoding used in the algorithm and NOT your own shift ranking
     Remark: shiftID has been defined in read_shift_system: 0 (early), 1 (day), 2 (late), 3 (night) and 4 (free)   FIX G3-5 */
    monthly_roster[nurseID][dayID]=shiftID;
}


int main (int argc, char * const argv[]) 
{
    /** GENERAL CHARACTERISTICS*/
    
    /// Specify the length of the planning horizon
    number_days = 28;
    /// This number i indicates that the first Sunday in the scheduling horizon is on the i'th day.
    weekend = 7;
    /// Specify the department to construct a roster for (department = A, B, C or D)
    strcpy(department, "A");
    if (argc > 1) strncpy(department, argv[1], 9);   /// FIX G3-6: ./roster B
    
    
    
    /// Analysis options (scripts/two_week_cycle.py): out=DIR, cycle2w, seed=N. Without them nothing changes.
    const char *out_root = NULL;
    for (int a = 2; a < argc; a++)  if (strncmp(argv[a], "out=", 4) == 0) out_root = argv[a] + 4;
    for (int a = 2; a < argc; a++)  if (strcmp(argv[a], "cycle2w") == 0) CYCLE_LEN = 14;
    for (int a = 2; a < argc; a++)  if (strncmp(argv[a], "seed=", 5) == 0) SEED = (unsigned) atoi(argv[a] + 5);
    if ((CYCLE_LEN != 7 || SEED != 1000) && out_root == NULL)
    { printf("cycle2w and seed=N need out=DIR, so that the base output in data/output is never overwritten\n");  return 1; }
    if (out_root != NULL)
    {
        const char *sub[7] = {"step0_budget/", "step1_preferences/", "step3_hiring/", "step4_template_input/",
                              "step5_monthly_roster/", "step6_improved_roster/", "input/"};
        const char **dir[7] = {&DIR_STEP0, &DIR_STEP1, &DIR_STEP3, &DIR_STEP4, &DIR_MONTHLY, &DIR_STEP6, NULL};
        for (int d = 0; d < 7; d++)
        {
            OUT_DIRS[d] = std::string(out_root) + "/" + sub[d];
            if (dir[d] != NULL) *dir[d] = OUT_DIRS[d].c_str();
        }
        if (CYCLE_LEN == 14) DIR_LINES = OUT_DIRS[6].c_str();
    }

    /// FIX G3-7: create the output folders
    const char *dirs[6] = {DIR_STEP0, DIR_STEP1, DIR_STEP3, DIR_STEP4, DIR_MONTHLY, DIR_STEP6};
    for (int d = 0; d < 6; d++)  std::filesystem::create_directories(dirs[d]);
    
    /** STEP 6: ./roster A improve [lambda]  -> vertical approach (step 5) + improvement, output in DIR_STEP6 */
    bool improve = (argc > 2) && (strcmp(argv[2], "improve") == 0);
    if (improve) { DIR_MONTHLY = DIR_STEP6;  if (argc > 3) LAMBDA = atof(argv[3]); }
    for (int a = 2; a < argc; a++)  if (strcmp(argv[a], "rest6") == 0) REST_11H = false;   ///< sensitivity: case text (late -> early allowed)
    for (int a = 2; a < argc; a++)  if (strcmp(argv[a], "week38") == 0) { WEEK_HOURS = 38.0;  POSTULATED = WEEK_HOURS * 4 / 9; }
    for (int a = 2; a < argc; a++)  if (strcmp(argv[a], "week40") == 0) { WEEK_HOURS = 40.0;  POSTULATED = WEEK_HOURS * 4 / 9; }
    for (int a = 2; a < argc; a++)  if (strncmp(argv[a], "penday=", 7) == 0) PEN_DAY = atoi(argv[a] + 7);   ///< sensitivity step 1
    bool use_plan = false;   ///< ./roster A assign 4 plan: hires of the integrated model (Hire_plan_dpt_X.txt) instead of CONTRACT
    for (int a = 2; a < argc; a++)  if (strcmp(argv[a], "plan") == 0) use_plan = true;
    
    /** CASE E: Giano's assignment procedure (./roster A assign [last step]) */
    if ((argc > 2) && (strcmp(argv[2], "assign") == 0))
    {
        int last = (argc > 3) ? atoi(argv[3]) : 4;
        srand(SEED);   ///< same seed as the template (1000) unless seed=N
        step0_budget();
        if (last >= 1)
        {
            step1_assign_preferred(false, "LITERAL", "_literal");   ///< case text, for comparison
            srand(SEED);
            step1_assign_preferred(true, "FIT", "");                 ///< chosen variant, input for step 2
        }
        if (last >= 2) step2_assign_remaining();
        if (last >= 3) step3_compare_and_write(use_plan);
        if (last >= 4) step4_write_template_input();
        return 0;
    }
    
    /** INITIALISATION */
    seed = (int) SEED;              ///< Initialisation of the seed (1000 unless seed=N)
    srand((unsigned) seed);			///< Initialisation of the random number generator
    
				
    read_input();			///< Read the required input data
    
    start_time = clock();
    procedure();			///< Construct the monthly roster
    if (improve) step6_improve();   ///< step 6
    elapsed_time = (float) (clock() - start_time)/CLOCKS_PER_SEC; ///<Keep track of the CPU time
    
    /** SPECIFICATION OF OUTPUT FILE OF MONTHLY ROSTER*/
    print_output();
    
    /** GENERATE ADDITIONAL OUTPUT DATA */
    evaluate_solution();
    
    return 0;
}

