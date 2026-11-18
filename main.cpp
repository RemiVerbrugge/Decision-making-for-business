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
#include <vector>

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

    Additions DMB Group 3 (Case E, Giano's assignment procedure):
    ./roster A assign   runs the assignment procedure instead of the monthly roster
    STEP 0  budget per nurse type x line of work (unit: 1 line = 1 full-time nurse, employment rate 1.00)
    STEP 1  preference score per nurse x budget component (Table 17); assign best matches, score <= 10
            run in two variants: LITERAL (case text) and FIT (chosen; on equal score prefer a component
            where the nurse fits without exceeding the budget)  */

#define NURSES 100
#define DAYS 30
#define SHIFTS	5
#define TYPES	2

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
    strcpy(filename, "files/Shift_system_dpt_");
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
    
    strcpy(filename, "files/Personnel_dpt_");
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
    strcpy(filename, "files/Cyclic_roster_dpt_");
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
        strcpy(filename, "files/Constraints_dpt_");
        strcat(filename, department);
        strcat(filename, ".txt");
        input = fopen(filename, "r");
        
        
        /// Read the min/max number of assignments over the complete scheduling period
        fscanf(input, "%d %d", &min_ass[k], &max_ass[k]);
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
    strcpy(filename, "files/Monthly_Roster_dpt_");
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
    strcpy(filename, "files/Violations_dpt_");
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
 Reads files/Lines_dpt_X.txt: per line of work its name, shift type, weekly pattern Mon-Sun (7 codes)
 and the number of type 1 and type 2 nurses (from D_Output_CaseE). The 28-day pattern is the week repeated.
 Writes files/Budget_dpt_X.txt.
 */
void step0_budget()
{
    budget.clear();
    strcpy(filename, "files/Lines_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    input = fopen(filename, "r");
    if (input == NULL) { printf("Cannot open %s\n", filename); exit(1); }

    char line[10], shift_letter[4];
    int week[7], per_type[3];
    while (fscanf(input, "%9s %3s", line, shift_letter) == 2)
    {
        for (i = 0; i < 7; i++)  fscanf(input, "%d", &week[i]);
        fscanf(input, "%d %d", &per_type[1], &per_type[2]);
        for (int t = 1; t <= 2; t++)
        {
            if (per_type[t] == 0) continue;
            BudgetComponent b;
            b.type = t;  b.line = line;  b.shift_type = shift_letter[0];
            for (i = 0; i < number_days; i++)  b.pattern.push_back(week[i % 7]);
            b.budget = per_type[t];   ///< 1 line = 1 full-time nurse (employment rate 1.00)
            b.assigned = 0;
            budget.push_back(b);
        }
    }
    fclose(input);

    /// Output, sorted by type then line
    strcpy(filename, "files/Budget_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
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
const int PEN_CANNOT = 10, PEN_NOT_PREFERRED = 5, PEN_DAY = 1, MAX_SCORE = 10;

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

/** Read files/Nurse_char_dpt_X.txt: number, employment rate, type, Table 17 text (tab separated) */
void read_nurse_characteristics()
{
    nurses.clear();
    strcpy(filename, "files/Nurse_char_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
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
    bool works[7];
    for (int d = 0; d < 7; d++)  works[d] = (b.pattern[d] != 0);

    if (n.cannot[shift_index(b.shift_type)])                score += PEN_CANNOT;          ///< cannot work this shift type
    if (n.no_weekend && (works[5] || works[6]))             score += PEN_CANNOT;          ///< cannot work weekends
    if (n.prefers != 0 && n.prefers != b.shift_type)        score += PEN_NOT_PREFERRED;   ///< prefers another shift type
    for (int d = 0; d < 7; d++)
    {
        if (n.day_off[d] && works[d])                       score += PEN_DAY;             ///< works on a preferred day off
        if (n.day_on[d] && !works[d])                       score += PEN_DAY;             ///< free on a preferred working day
    }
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
 Writes files/Scores_dpt_X.txt (all scores), files/Assignment_step1<suffix>_dpt_X.txt and one line in
 files/Step1_comparison_dpt_X.txt.
 */
void step1_assign_preferred(bool fit_first, const char *variant, const char *suffix)
{
    read_nurse_characteristics();
    for (size_t b = 0; b < budget.size(); b++)  budget[b].assigned = 0;
    const double EPS = 1e-9;

    /// All scores, for checking by hand
    strcpy(filename, "files/Scores_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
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
    strcpy(filename, "files/Assignment_step1");  strcat(filename, suffix);  strcat(filename, "_dpt_");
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
    strcpy(filename, "files/Step1_comparison_dpt_");  strcat(filename, department);  strcat(filename, ".txt");
    output = fopen(filename, fit_first ? "a" : "w");
    if (!fit_first)
        fprintf(output, "variant\tassigned\tnurses\ttotal_score\topen_type1\topen_type2\tabove_type1\tabove_type2\n");
    fprintf(output, "%s\t%d\t%d\t%d\t%.2f\t%.2f\t%.2f\t%.2f\n", variant, n_assigned, (int) nurses.size(), total_score,
            open_total[1], open_total[2], over_total[1], over_total[2]);
    fclose(output);
}

/**
 Write your own procedure to construct a monthly nurse roster
 */
void procedure()
{
    /**TO IMPLEMENT*/
    
    for (k = 0; k < number_nurses; k++)			// Example: set your monthly roster exactly equal to the cyclic roster
    {	for (i = 0; i < number_days; i++)
        monthly_roster[k][i] = cyclic_roster[k][i];
    }	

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
    
    
    
    /** CASE E: Giano's assignment procedure (./roster A assign) */
    if ((argc > 2) && (strcmp(argv[2], "assign") == 0))
    {
        srand((unsigned) 1000);   ///< same seed as the template
        step0_budget();
        step1_assign_preferred(false, "LITERAL", "_literal");   ///< case text, for comparison
        srand((unsigned) 1000);
        step1_assign_preferred(true, "FIT", "");                 ///< chosen variant, input for step 2
        return 0;
    }
    
    /** INITIALISATION */
    seed = (int)1000;               ///< Initialisation of the seed
    srand((unsigned) seed);			///< Initialisation of the random number generator
    
				
    read_input();			///< Read the required input data
    
    start_time = clock();
    procedure();			///< Construct the monthly roster
    elapsed_time = (float) (clock() - start_time)/CLOCKS_PER_SEC; ///<Keep track of the CPU time
    
    /** SPECIFICATION OF OUTPUT FILE OF MONTHLY ROSTER*/
    print_output();
    
    /** GENERATE ADDITIONAL OUTPUT DATA */
    evaluate_solution();
    
    return 0;
}

